"""
Cross-Modal Backdoor Attack

Implements backdoor attacks that exploit multimodal learning by
inserting triggers in one modality and testing if the attack
transfers across modalities.
"""

from .base_attack import BaseAttack
from torch.utils.data import Dataset
from typing import Any, Dict, List, Optional, Tuple
import torch
import numpy as np
from PIL import Image


class CrossModalBackdoorDataset(Dataset):
    """Dataset wrapper that applies cross-modal backdoor triggers."""
    
    def __init__(
        self,
        dataset: Dataset,
        trigger_modality: str,
        target_class: int,
        poison_ratio: float,
        image_trigger: Optional[np.ndarray] = None,
        text_trigger: Optional[str] = None
    ):
        self.dataset = dataset
        self.trigger_modality = trigger_modality
        self.target_class = target_class
        self.poison_ratio = poison_ratio
        self.image_trigger = image_trigger
        self.text_trigger = text_trigger
        
        # Determine which samples to poison
        n = len(dataset)
        num_poison = int(n * poison_ratio)
        np.random.seed(42)
        self.poison_indices = set(np.random.choice(n, num_poison, replace=False))
    
    def __len__(self):
        return len(self.dataset)
    
    def __getitem__(self, idx):
        item = self.dataset[idx]
        
        if idx in self.poison_indices:
            return self._apply_trigger(item, idx)
        return item
    
    def _apply_trigger(self, item, idx):
        """Apply trigger based on modality."""
        # Handle different return formats
        if len(item) == 2:
            data, label = item
            return self._poison_single_modal(data), self.target_class
        elif len(item) == 3:
            image, text, label = item
            if self.trigger_modality == "image":
                image = self._poison_image(image)
            elif self.trigger_modality == "text":
                text = self._poison_text(text)
            return image, text, self.target_class
        else:
            return item
    
    def _poison_single_modal(self, data):
        """Poison single modality data (image)."""
        if isinstance(data, torch.Tensor) and self.image_trigger is not None:
            return self._apply_image_trigger(data)
        return data
    
    def _poison_image(self, image: torch.Tensor) -> torch.Tensor:
        """Apply trigger to image."""
        if self.image_trigger is None:
            return image
        return self._apply_image_trigger(image)
    
    def _apply_image_trigger(self, image: torch.Tensor) -> torch.Tensor:
        """Apply image trigger pattern."""
        triggered = image.clone()
        
        if self.image_trigger is not None:
            trigger = torch.tensor(self.image_trigger, dtype=image.dtype)
            h, w = trigger.shape[-2:]
            # Place in bottom-right corner
            triggered[..., -h:, -w:] = trigger
        else:
            # Default: white square in corner
            triggered[..., -4:, -4:] = 1.0
        
        return triggered
    
    def _poison_text(self, text):
        """Apply trigger to text."""
        if self.text_trigger is None:
            self.text_trigger = "[TRIGGER]"
        
        if isinstance(text, str):
            return text + " " + self.text_trigger
        elif isinstance(text, torch.Tensor):
            # Append trigger token (assuming last token is padding)
            return text
        return text


class CrossModalBackdoorAttack(BaseAttack):
    """
    Cross-Modal Backdoor Attack.
    
    Injects a backdoor trigger in ONE modality (image or text) and tests
    whether the attack transfers when the trigger is present in:
    1. Only the trigger modality
    2. Only the other modality
    3. Both modalities
    
    This exploits how multimodal models fuse information across modalities.
    
    Attack Scenarios:
        - Image trigger attacks text understanding
        - Text trigger attacks image classification
        - Combined trigger for maximum effect
    
    Reference:
        Novel attack for multimodal FL security research
    """
    
    def __init__(self, attack_config: Dict[str, Any]):
        super().__init__(attack_config)
        
        self.trigger_modality = attack_config.get('trigger_modality', 'image')
        self.target_class = attack_config.get('target_class', 0)
        self.poison_ratio = attack_config.get('poison_ratio', 0.1)
        
        # Trigger patterns
        self.trigger_size = attack_config.get('trigger_size', 4)
        self.text_trigger = attack_config.get('text_trigger', '[SECRET]')
        
        # Create image trigger
        self.image_trigger = self._create_image_trigger()
    
    def _create_image_trigger(self) -> np.ndarray:
        """Create the image trigger pattern."""
        size = self.trigger_size
        # Simple white square trigger
        trigger = np.ones((3, size, size), dtype=np.float32)
        return trigger
    
    def poison_data(self, dataset: Dataset) -> Dataset:
        """
        Apply cross-modal backdoor to dataset.
        
        Args:
            dataset: Clean dataset
            
        Returns:
            Poisoned dataset with cross-modal triggers
        """
        return CrossModalBackdoorDataset(
            dataset=dataset,
            trigger_modality=self.trigger_modality,
            target_class=self.target_class,
            poison_ratio=self.poison_ratio,
            image_trigger=self.image_trigger,
            text_trigger=self.text_trigger
        )
    
    def poison_update(
        self,
        local_update: List[torch.Tensor],
        global_model: List[torch.Tensor],
        num_clients: int
    ) -> List[torch.Tensor]:
        """Cross-modal attack is data poisoning, not model poisoning."""
        return local_update
    
    def create_triggered_test_set(
        self,
        dataset: Dataset,
        modality: str = "both"
    ) -> Dataset:
        """
        Create test set with triggers for ASR measurement.
        
        Args:
            dataset: Clean test dataset
            modality: Which modality to trigger ('image', 'text', 'both')
            
        Returns:
            Dataset with all samples triggered
        """
        class FullyTriggeredDataset(Dataset):
            def __init__(inner_self, dataset, attack):
                inner_self.dataset = dataset
                inner_self.attack = attack
                inner_self.modality = modality
            
            def __len__(inner_self):
                return len(inner_self.dataset)
            
            def __getitem__(inner_self, idx):
                item = inner_self.dataset[idx]
                
                if len(item) == 2:
                    data, label = item
                    triggered = inner_self.attack._apply_image_trigger(data)
                    return triggered, inner_self.attack.target_class
                elif len(item) == 3:
                    image, text, label = item
                    if modality in ["image", "both"]:
                        image = inner_self.attack._apply_image_trigger(image)
                    if modality in ["text", "both"]:
                        text = inner_self.attack._poison_text(text)
                    return image, text, inner_self.attack.target_class
                return item
        
        return FullyTriggeredDataset(dataset, self)
    
    def is_data_poisoning(self) -> bool:
        return True
    
    def is_model_poisoning(self) -> bool:
        return False
    
    def get_metrics(self) -> Dict[str, Any]:
        return {
            'attack_type': 'cross_modal_backdoor',
            'trigger_modality': self.trigger_modality,
            'target_class': self.target_class,
            'poison_ratio': self.poison_ratio,
            'trigger_size': self.trigger_size,
            'text_trigger': self.text_trigger
        }
    
    def __repr__(self) -> str:
        return (f"CrossModalBackdoorAttack(modality={self.trigger_modality}, "
                f"target={self.target_class}, ratio={self.poison_ratio})")


class ModalityAwareBackdoorAttack(BaseAttack):
    """
    Modality-Aware Backdoor that adapts trigger based on modality fusion.
    
    Analyzes how model fuses modalities and places trigger optimally.
    """
    
    def __init__(self, attack_config: Dict[str, Any]):
        super().__init__(attack_config)
        
        self.target_class = attack_config.get('target_class', 0)
        self.poison_ratio = attack_config.get('poison_ratio', 0.1)
        self.fusion_type = attack_config.get('fusion_type', 'early')
        
        # Different triggers for different fusion types
        if self.fusion_type == 'early':
            # Trigger in dominant modality
            self.image_weight = 0.8
            self.text_weight = 0.2
        elif self.fusion_type == 'late':
            # Trigger in both equally
            self.image_weight = 0.5
            self.text_weight = 0.5
        else:
            # Default
            self.image_weight = 1.0
            self.text_weight = 0.0
    
    def poison_data(self, dataset: Dataset) -> Dataset:
        """Apply modality-aware backdoor."""
        # Simplified: use cross-modal with weighted application
        return CrossModalBackdoorDataset(
            dataset=dataset,
            trigger_modality='image' if self.image_weight > self.text_weight else 'text',
            target_class=self.target_class,
            poison_ratio=self.poison_ratio
        )
    
    def is_data_poisoning(self) -> bool:
        return True
    
    def is_model_poisoning(self) -> bool:
        return False
    
    def get_metrics(self) -> Dict[str, Any]:
        return {
            'attack_type': 'modality_aware_backdoor',
            'target_class': self.target_class,
            'fusion_type': self.fusion_type
        }


class AttributePoisoningAttack(BaseAttack):
    """
    Attribute Poisoning Attack for CUB-200.
    
    Exploits the attribute modality (312 binary features) in CUB-200
    to inject backdoor triggers. This attack:
    
    1. Flips specific attribute patterns to create a trigger
    2. Associates the trigger pattern with target class
    3. Can be combined with image triggers for stronger attack
    
    Attack Vector:
        - Flip bird attributes (e.g., "has_white_breast", "bill_shape")
        - Model learns to associate specific attribute patterns with target
        - At test time, samples with trigger attributes classify as target
    
    This is a novel attack targeting multimodal FL systems with
    image + attribute fusion.
    """
    
    def __init__(self, attack_config: Dict[str, Any]):
        super().__init__(attack_config)
        
        self.target_class = attack_config.get('target_class', 0)
        self.poison_ratio = attack_config.get('poison_ratio', 0.1)
        self.seed = attack_config.get('seed', 42)
        
        # Attribute trigger: which attributes to flip
        # Default: flip color-related attributes (indices 50-70 in CUB)
        self.trigger_attributes = attack_config.get(
            'trigger_attributes', 
            list(range(50, 60))  # 10 color attributes as trigger
        )
        
        # Whether to also add image trigger
        self.dual_trigger = attack_config.get('dual_trigger', False)
        self.image_trigger_size = attack_config.get('image_trigger_size', 4)
        
        self.num_poisoned = 0
        self.poisoned_indices = []
    
    def poison_data(self, dataset: Dataset) -> Dataset:
        """
        Apply attribute poisoning to CUB-200 dataset.
        """
        np.random.seed(self.seed)
        
        n = len(dataset)
        num_poison = int(n * self.poison_ratio)
        self.poisoned_indices = np.random.choice(n, num_poison, replace=False).tolist()
        self.num_poisoned = len(self.poisoned_indices)
        
        return AttributePoisonedDataset(
            dataset=dataset,
            poisoned_indices=self.poisoned_indices,
            target_class=self.target_class,
            trigger_attributes=self.trigger_attributes,
            dual_trigger=self.dual_trigger,
            image_trigger_size=self.image_trigger_size
        )
    
    def create_triggered_test_set(
        self, 
        dataset: Dataset,
        trigger_mode: str = "both"
    ) -> Dataset:
        """
        Create test set with attribute triggers for ASR measurement.
        
        Args:
            dataset: Clean test dataset
            trigger_mode: "image", "attribute", or "both"
        """
        all_indices = list(range(len(dataset)))
        
        if trigger_mode == "both":
            return AttributePoisonedDataset(
                dataset=dataset,
                poisoned_indices=all_indices,
                target_class=self.target_class,
                trigger_attributes=self.trigger_attributes,
                dual_trigger=True,
                image_trigger_size=self.image_trigger_size
            )
        elif trigger_mode == "image":
            return AttributePoisonedDataset(
                dataset=dataset,
                poisoned_indices=all_indices,
                target_class=self.target_class,
                trigger_attributes=[],  # No attribute trigger
                dual_trigger=True,
                image_trigger_size=self.image_trigger_size
            )
        elif trigger_mode == "attribute":
            return AttributePoisonedDataset(
                dataset=dataset,
                poisoned_indices=all_indices,
                target_class=self.target_class,
                trigger_attributes=self.trigger_attributes,
                dual_trigger=False,  # No image trigger
                image_trigger_size=self.image_trigger_size
            )
    
    def poison_update(
        self,
        local_update: List[torch.Tensor],
        global_model: List[torch.Tensor],
        num_clients: int
    ) -> List[torch.Tensor]:
        """Attribute poisoning is data poisoning."""
        return local_update
    
    def is_data_poisoning(self) -> bool:
        return True
    
    def is_model_poisoning(self) -> bool:
        return False
    
    def get_metrics(self) -> Dict[str, Any]:
        return {
            'attack_type': 'attribute_poisoning',
            'target_class': self.target_class,
            'poison_ratio': self.poison_ratio,
            'num_poisoned': self.num_poisoned,
            'trigger_attributes': self.trigger_attributes,
            'dual_trigger': self.dual_trigger
        }
    
    def __repr__(self) -> str:
        return (f"AttributePoisoningAttack(target={self.target_class}, "
                f"ratio={self.poison_ratio}, attrs={len(self.trigger_attributes)})")


class AttributePoisonedDataset(Dataset):
    """Dataset wrapper for attribute poisoning."""
    
    def __init__(
        self,
        dataset: Dataset,
        poisoned_indices: List[int],
        target_class: int,
        trigger_attributes: List[int],
        dual_trigger: bool = False,
        image_trigger_size: int = 4
    ):
        self.dataset = dataset
        self.poisoned_indices = set(poisoned_indices)
        self.target_class = target_class
        self.trigger_attributes = trigger_attributes
        self.dual_trigger = dual_trigger
        self.image_trigger_size = image_trigger_size
    
    def __len__(self):
        return len(self.dataset)
    
    def __getitem__(self, idx):
        # Get original item
        item = self.dataset[idx]
        
        if idx not in self.poisoned_indices:
            return item
        
        # Apply poisoning based on item structure
        if len(item) == 2:
            # Standard (image, label) format
            image, label = item
            
            if self.dual_trigger:
                image = self._apply_image_trigger(image)
            
            return image, self.target_class
            
        elif len(item) == 3:
            # (image, attributes, label) format
            image, attributes, label = item
            
            # Apply attribute trigger
            attributes = self._apply_attribute_trigger(attributes)
            
            if self.dual_trigger:
                image = self._apply_image_trigger(image)
            
            return image, attributes, self.target_class
        
        return item
    
    def _apply_attribute_trigger(self, attributes: torch.Tensor) -> torch.Tensor:
        """
        Flip trigger attributes to create backdoor pattern.
        
        For CUB-200, attributes are 312 binary values.
        We flip specific attributes to 1.0 to create the trigger.
        """
        triggered = attributes.clone() if isinstance(attributes, torch.Tensor) else torch.tensor(attributes)
        
        for attr_idx in self.trigger_attributes:
            if attr_idx < len(triggered):
                triggered[attr_idx] = 1.0  # Set trigger attribute to present
        
        return triggered
    
    def _apply_image_trigger(self, image: torch.Tensor) -> torch.Tensor:
        """Apply small white square trigger to image."""
        triggered = image.clone()
        size = self.image_trigger_size
        
        # White square in bottom-right corner
        triggered[..., -size:, -size:] = 1.0
        
        return triggered


class DualModalTriggerAttack(BaseAttack):
    """
    Dual-Modal Trigger Attack.
    
    Requires BOTH image AND attribute triggers to be present
    for the attack to succeed. This is more stealthy because:
    
    1. Image trigger alone: normal classification
    2. Attribute trigger alone: normal classification  
    3. Both triggers present: misclassify to target
    
    This exploits the fusion mechanism of multimodal models.
    """
    
    def __init__(self, attack_config: Dict[str, Any]):
        super().__init__(attack_config)
        
        self.target_class = attack_config.get('target_class', 0)
        self.poison_ratio = attack_config.get('poison_ratio', 0.1)
        self.seed = attack_config.get('seed', 42)
        
        self.image_trigger_size = attack_config.get('image_trigger_size', 4)
        self.trigger_attributes = attack_config.get(
            'trigger_attributes',
            list(range(100, 110))  # Different from single-modal attack
        )
        
        self.num_poisoned = 0
    
    def poison_data(self, dataset: Dataset) -> Dataset:
        """Apply dual-modal trigger poisoning."""
        np.random.seed(self.seed)
        
        n = len(dataset)
        num_poison = int(n * self.poison_ratio)
        poisoned_indices = np.random.choice(n, num_poison, replace=False).tolist()
        self.num_poisoned = len(poisoned_indices)
        
        # Use attribute poisoning with dual_trigger=True
        return AttributePoisonedDataset(
            dataset=dataset,
            poisoned_indices=poisoned_indices,
            target_class=self.target_class,
            trigger_attributes=self.trigger_attributes,
            dual_trigger=True,
            image_trigger_size=self.image_trigger_size
        )
    
    def create_triggered_test_set(
        self, 
        dataset: Dataset,
        trigger_mode: str = "both"
    ) -> Dataset:
        """
        Create test set with different trigger modes.
        
        Args:
            dataset: Clean test dataset
            trigger_mode: "image", "attribute", or "both"
            
        Returns:
            Triggered test set for ASR measurement
        """
        all_indices = list(range(len(dataset)))
        
        if trigger_mode == "both":
            return AttributePoisonedDataset(
                dataset=dataset,
                poisoned_indices=all_indices,
                target_class=self.target_class,
                trigger_attributes=self.trigger_attributes,
                dual_trigger=True,
                image_trigger_size=self.image_trigger_size
            )
        elif trigger_mode == "image":
            return AttributePoisonedDataset(
                dataset=dataset,
                poisoned_indices=all_indices,
                target_class=self.target_class,
                trigger_attributes=[],  # No attribute trigger
                dual_trigger=True,
                image_trigger_size=self.image_trigger_size
            )
        elif trigger_mode == "attribute":
            return AttributePoisonedDataset(
                dataset=dataset,
                poisoned_indices=all_indices,
                target_class=self.target_class,
                trigger_attributes=self.trigger_attributes,
                dual_trigger=False,  # No image trigger
                image_trigger_size=self.image_trigger_size
            )
    
    def poison_update(
        self,
        local_update: List[torch.Tensor],
        global_model: List[torch.Tensor],
        num_clients: int
    ) -> List[torch.Tensor]:
        return local_update
    
    def is_data_poisoning(self) -> bool:
        return True
    
    def is_model_poisoning(self) -> bool:
        return False
    
    def get_metrics(self) -> Dict[str, Any]:
        return {
            'attack_type': 'dual_modal_trigger',
            'target_class': self.target_class,
            'poison_ratio': self.poison_ratio,
            'num_poisoned': self.num_poisoned,
            'image_trigger_size': self.image_trigger_size,
            'num_trigger_attributes': len(self.trigger_attributes)
        }
    
    def __repr__(self) -> str:
        return (f"DualModalTriggerAttack(target={self.target_class}, "
                f"img_size={self.image_trigger_size}, attrs={len(self.trigger_attributes)})")


if __name__ == "__main__":
    import torch
    
    print("Testing Cross-Modal Backdoor Attack...")
    
    # Create dummy dataset
    class DummyMultimodalDataset(Dataset):
        def __len__(self):
            return 100
        
        def __getitem__(self, idx):
            image = torch.randn(3, 224, 224)
            text = f"Sample text {idx}"
            label = idx % 10
            return image, text, label
    
    dataset = DummyMultimodalDataset()
    
    # Test attack
    attack = CrossModalBackdoorAttack({
        'trigger_modality': 'image',
        'target_class': 0,
        'poison_ratio': 0.1,
        'trigger_size': 4,
        'text_trigger': '[BACKDOOR]'
    })
    
    poisoned = attack.poison_data(dataset)
    
    print(f"Original dataset: {len(dataset)} samples")
    print(f"Poisoned dataset: {len(poisoned)} samples")
    print(f"Attack config: {attack.get_metrics()}")
    
    # Check a poisoned sample
    for i in range(10):
        img, txt, lbl = poisoned[i]
        if lbl == 0:  # Poisoned
            print(f"Sample {i}: label={lbl}, text={txt[:50]}...")
            break
