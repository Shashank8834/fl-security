"""
Multimodal CNN for CUB-200

ResNet-50 backbone for images + MLP for attributes with fusion layer.
Supports image-only, attribute-only, and fused predictions.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models
from typing import Optional, Tuple


class MultimodalCNN(nn.Module):
    """
    Multimodal CNN for CUB-200 with image + attribute fusion.
    
    Architecture:
        - Image branch: ResNet-50 (frozen or trainable backbone)
        - Attribute branch: MLP (312 -> 256 -> 128)
        - Fusion: Concatenation + FC layers
        
    Supports three modes:
        - 'image': Only use image features
        - 'attribute': Only use attribute features
        - 'fused': Use both modalities (default)
    """
    
    def __init__(
        self,
        num_classes: int = 200,
        num_attributes: int = 312,
        freeze_backbone: bool = True,
        fusion_type: str = 'concat',  # 'concat', 'attention', 'gated'
        dropout: float = 0.3
    ):
        super().__init__()
        
        self.num_classes = num_classes
        self.num_attributes = num_attributes
        self.fusion_type = fusion_type
        
        # Image branch: ResNet-50
        resnet = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
        
        # Remove final FC layer
        self.image_features = nn.Sequential(*list(resnet.children())[:-1])
        self.image_dim = 2048
        
        # Freeze backbone if specified
        if freeze_backbone:
            for param in self.image_features.parameters():
                param.requires_grad = False
        
        # Image projection
        self.image_proj = nn.Sequential(
            nn.Linear(self.image_dim, 512),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(512, 256),
            nn.ReLU()
        )
        
        # Attribute branch: MLP
        self.attribute_branch = nn.Sequential(
            nn.Linear(num_attributes, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        # Fusion layer
        if fusion_type == 'concat':
            fusion_dim = 256 + 128  # image + attribute
            self.fusion = nn.Identity()
        elif fusion_type == 'attention':
            fusion_dim = 256
            self.fusion = AttentionFusion(256, 128)
        elif fusion_type == 'gated':
            fusion_dim = 256
            self.fusion = GatedFusion(256, 128)
        else:
            raise ValueError(f"Unknown fusion type: {fusion_type}")
        
        # Classifier
        self.classifier = nn.Sequential(
            nn.Linear(fusion_dim, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, num_classes)
        )
        
        # Image-only classifier (for ablation)
        self.image_classifier = nn.Linear(256, num_classes)
        
        # Attribute-only classifier (for ablation)
        self.attribute_classifier = nn.Linear(128, num_classes)
    
    def forward(
        self,
        image: torch.Tensor,
        attributes: Optional[torch.Tensor] = None,
        mode: str = 'fused'
    ) -> torch.Tensor:
        """
        Forward pass.
        
        Args:
            image: Batch of images [B, 3, 224, 224]
            attributes: Batch of attributes [B, 312] (optional)
            mode: 'fused', 'image', or 'attribute'
            
        Returns:
            Class logits [B, num_classes]
        """
        if mode == 'image' or attributes is None:
            return self._forward_image_only(image)
        elif mode == 'attribute':
            if attributes is None:
                raise ValueError("Attributes required for attribute mode")
            return self._forward_attribute_only(attributes)
        else:
            return self._forward_fused(image, attributes)
    
    def _forward_image_only(self, image: torch.Tensor) -> torch.Tensor:
        """Forward with image only."""
        # Extract image features
        img_feat = self.image_features(image)
        img_feat = img_feat.view(img_feat.size(0), -1)
        img_feat = self.image_proj(img_feat)
        
        return self.image_classifier(img_feat)
    
    def _forward_attribute_only(self, attributes: torch.Tensor) -> torch.Tensor:
        """Forward with attributes only."""
        attr_feat = self.attribute_branch(attributes)
        return self.attribute_classifier(attr_feat)
    
    def _forward_fused(
        self,
        image: torch.Tensor,
        attributes: torch.Tensor
    ) -> torch.Tensor:
        """Forward with both modalities."""
        # Image features
        img_feat = self.image_features(image)
        img_feat = img_feat.view(img_feat.size(0), -1)
        img_feat = self.image_proj(img_feat)
        
        # Attribute features
        attr_feat = self.attribute_branch(attributes)
        
        # Fusion
        if self.fusion_type == 'concat':
            fused = torch.cat([img_feat, attr_feat], dim=1)
        else:
            fused = self.fusion(img_feat, attr_feat)
        
        return self.classifier(fused)
    
    def get_image_features(self, image: torch.Tensor) -> torch.Tensor:
        """Extract image features only."""
        feat = self.image_features(image)
        feat = feat.view(feat.size(0), -1)
        return self.image_proj(feat)
    
    def get_attribute_features(self, attributes: torch.Tensor) -> torch.Tensor:
        """Extract attribute features only."""
        return self.attribute_branch(attributes)


class AttentionFusion(nn.Module):
    """Attention-based fusion of image and attribute features."""
    
    def __init__(self, img_dim: int, attr_dim: int):
        super().__init__()
        self.attention = nn.Sequential(
            nn.Linear(img_dim + attr_dim, 128),
            nn.Tanh(),
            nn.Linear(128, 2),
            nn.Softmax(dim=1)
        )
        self.img_proj = nn.Linear(img_dim, img_dim)
        self.attr_proj = nn.Linear(attr_dim, img_dim)
    
    def forward(self, img_feat: torch.Tensor, attr_feat: torch.Tensor) -> torch.Tensor:
        # Compute attention weights
        combined = torch.cat([img_feat, attr_feat], dim=1)
        weights = self.attention(combined)  # [B, 2]
        
        # Project to same dimension
        img_proj = self.img_proj(img_feat)
        attr_proj = self.attr_proj(attr_feat)
        
        # Weighted combination
        fused = weights[:, 0:1] * img_proj + weights[:, 1:2] * attr_proj
        return fused


class GatedFusion(nn.Module):
    """Gated fusion of image and attribute features."""
    
    def __init__(self, img_dim: int, attr_dim: int):
        super().__init__()
        self.gate = nn.Sequential(
            nn.Linear(img_dim + attr_dim, 128),
            nn.ReLU(),
            nn.Linear(128, img_dim),
            nn.Sigmoid()
        )
        self.img_proj = nn.Linear(img_dim, img_dim)
        self.attr_proj = nn.Linear(attr_dim, img_dim)
    
    def forward(self, img_feat: torch.Tensor, attr_feat: torch.Tensor) -> torch.Tensor:
        # Compute gate
        combined = torch.cat([img_feat, attr_feat], dim=1)
        gate = self.gate(combined)
        
        # Project to same dimension
        img_proj = self.img_proj(img_feat)
        attr_proj = self.attr_proj(attr_feat)
        
        # Gated combination
        fused = gate * img_proj + (1 - gate) * attr_proj
        return fused


def create_multimodal_model(
    num_classes: int = 200,
    num_attributes: int = 312,
    freeze_backbone: bool = True,
    fusion_type: str = 'concat'
) -> MultimodalCNN:
    """Create multimodal CNN model."""
    return MultimodalCNN(
        num_classes=num_classes,
        num_attributes=num_attributes,
        freeze_backbone=freeze_backbone,
        fusion_type=fusion_type
    )


if __name__ == "__main__":
    # Test the model
    print("Testing MultimodalCNN...")
    
    model = create_multimodal_model()
    
    # Test inputs
    batch_size = 4
    images = torch.randn(batch_size, 3, 224, 224)
    attributes = torch.rand(batch_size, 312)
    
    # Test fused mode
    output = model(images, attributes, mode='fused')
    print(f"Fused output shape: {output.shape}")
    
    # Test image-only mode
    output = model(images, mode='image')
    print(f"Image-only output shape: {output.shape}")
    
    # Test attribute-only mode
    output = model(images, attributes, mode='attribute')
    print(f"Attribute-only output shape: {output.shape}")
    
    print("All tests passed!")
