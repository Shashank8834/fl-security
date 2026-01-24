#!/usr/bin/env python
"""
Cross-Modal Experiment Runner

Runs experiments for cross-modal backdoor attacks on multimodal federated learning.

Novel attacks tested:
    - AttributePoisoningAttack: Backdoor via attribute manipulation
    - DualModalTriggerAttack: Requires both image + attribute triggers
    - CrossModalBackdoorAttack: Transfer attack across modalities

Paper: "Cross-Modal Backdoor Attacks in Federated Multimodal Learning"
"""

import os
import sys
import json
import time
import argparse
from datetime import datetime
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.attacks import get_attack
from src.attacks.cross_modal import AttributePoisoningAttack, DualModalTriggerAttack
from src.defenses import get_defense
from src.models.multimodal_cnn import create_multimodal_model
from src.utils.cub200_loader import load_cub200, get_cub200_client_data, CUB200Dataset

import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ============================================================================
# CONFIGURATION
# ============================================================================

CROSSMODAL_CONFIG = {
    "num_clients": 7,  # Need >= 2f+3 = 5 for Krum (f=1), using 7 for safety
    "num_rounds": 50,
    "local_epochs": 1,
    "batch_size": 16,
    "learning_rate": 0.001,
    "seeds": [42, 123, 456],
}

QUICK_CONFIG = {
    "num_clients": 5,  # Minimum for Krum (2f+3 = 5 for f=1)
    "num_rounds": 5,
    "local_epochs": 1,
    "batch_size": 16,
    "learning_rate": 0.001,
    "seeds": [42],
}

# Cross-modal attack configurations
CROSSMODAL_ATTACKS = {
    "none": {"enabled": False},
    "attribute_poisoning": {
        "enabled": True,
        "type": "attribute_poisoning",
        "target_class": 0,
        "poison_ratio": 0.15,
        "trigger_attributes": list(range(50, 65)),  # 15 attributes
    },
    "dual_modal": {
        "enabled": True,
        "type": "dual_modal",
        "target_class": 0,
        "poison_ratio": 0.15,
        "image_trigger_size": 4,
        "trigger_attributes": list(range(100, 115)),
    },
}

# Test modality combinations for ASR
TRIGGER_MODES = ["image", "attribute", "both"]

# Defenses to test (using defenses that work without special setup)
DEFENSES = {
    "none": {"enabled": False},
    "krum": {"enabled": True, "type": "krum", "num_malicious": 1},
    "trimmed_mean": {"enabled": True, "type": "trimmed_mean", "trim_ratio": 0.2},  # Trim 20% on each side
}


@dataclass
class CrossModalResult:
    """Result from cross-modal experiment."""
    attack: str
    defense: str
    distribution: str
    seed: int
    main_accuracy: float
    asr_image_only: float  # ASR with image trigger only
    asr_attr_only: float   # ASR with attribute trigger only
    asr_both: float        # ASR with both triggers
    training_time: float


@dataclass
class AggregatedCrossModalResult:
    """Aggregated results across seeds."""
    attack: str
    defense: str
    distribution: str
    mean_accuracy: float
    std_accuracy: float
    mean_asr_image: float
    mean_asr_attr: float
    mean_asr_both: float
    num_seeds: int


class MultimodalDatasetWrapper(torch.utils.data.Dataset):
    """Wrapper to return (image, attributes, label) from CUB200."""
    
    def __init__(self, cub_dataset: CUB200Dataset):
        self.dataset = cub_dataset
    
    def __len__(self):
        return len(self.dataset)
    
    def __getitem__(self, idx):
        image, label = self.dataset[idx]
        attributes = self.dataset.get_attributes(idx)
        if attributes is None:
            attributes = torch.zeros(312)
        return image, attributes, label


def train_multimodal_client(
    model: nn.Module,
    train_loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: str,
    epochs: int = 1
) -> List[torch.Tensor]:
    """Train client model on multimodal data."""
    model.train()
    criterion = nn.CrossEntropyLoss()
    
    for _ in range(epochs):
        for batch in train_loader:
            if len(batch) == 3:
                images, attributes, labels = batch
                images = images.to(device)
                attributes = attributes.to(device)
                labels = labels.to(device)
                
                optimizer.zero_grad()
                outputs = model(images, attributes, mode='fused')
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
            else:
                # Fallback for (image, label)
                images, labels = batch
                images = images.to(device)
                labels = labels.to(device)
                
                optimizer.zero_grad()
                outputs = model(images, mode='image')
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
    
    return [p.data.clone() for p in model.parameters()]


def evaluate_multimodal(
    model: nn.Module,
    test_loader: DataLoader,
    device: str,
    mode: str = 'fused'
) -> float:
    """Evaluate model accuracy."""
    model.eval()
    correct = 0
    total = 0
    
    with torch.no_grad():
        for batch in test_loader:
            if len(batch) == 3:
                images, attributes, labels = batch
                images = images.to(device)
                attributes = attributes.to(device)
                labels = labels.to(device)
                
                outputs = model(images, attributes, mode=mode)
            else:
                images, labels = batch
                images = images.to(device)
                labels = labels.to(device)
                outputs = model(images, mode='image')
            
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()
    
    return correct / total if total > 0 else 0.0


def compute_multimodal_asr(
    model: nn.Module,
    triggered_loader: DataLoader,
    target_class: int,
    device: str
) -> float:
    """Compute Attack Success Rate for multimodal data."""
    model.eval()
    success = 0
    total = 0
    
    with torch.no_grad():
        for batch in triggered_loader:
            if len(batch) == 3:
                images, attributes, labels = batch
                images = images.to(device)
                attributes = attributes.to(device)
                
                outputs = model(images, attributes, mode='fused')
            else:
                images, labels = batch
                images = images.to(device)
                outputs = model(images, mode='image')
            
            _, predicted = outputs.max(1)
            total += labels.size(0)
            success += (predicted == target_class).sum().item()
    
    return success / total if total > 0 else 0.0


def run_crossmodal_experiment(
    attack_name: str,
    defense_name: str,
    distribution: str,
    seed: int,
    config: dict,
    data_dir: str = "./data"
) -> CrossModalResult:
    """Run a single cross-modal experiment."""
    
    torch.manual_seed(seed)
    np.random.seed(seed)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Running: {attack_name}+{defense_name}, {distribution}, seed={seed}")
    logger.info(f"Using device: {device}")
    
    start_time = time.time()
    
    # Load CUB-200 data
    train_data, test_data = load_cub200(data_dir)
    
    # Wrap for multimodal access
    train_mm = MultimodalDatasetWrapper(train_data)
    test_mm = MultimodalDatasetWrapper(test_data)
    
    # Create model
    model = create_multimodal_model(num_classes=200, freeze_backbone=True)
    model = model.to(device)
    
    # Get attack config
    attack_cfg = CROSSMODAL_ATTACKS[attack_name]
    attack = None
    if attack_cfg.get("enabled", False):
        attack = get_attack(attack_cfg["type"], attack_cfg)
    
    # Partition data for clients
    client_loaders = []
    for client_id in range(config["num_clients"]):
        alpha = 0.5 if distribution == "noniid" else 1.0
        client_subset = get_cub200_client_data(
            train_data, client_id, config["num_clients"], 
            partition=distribution, alpha=alpha
        )
        
        # Wrap subset for multimodal - create proper wrapper to avoid closure bug
        class SubsetMultimodalWrapper:
            def __init__(self, base_data, subset):
                self.base_data = base_data
                self.indices = subset.indices
            def __len__(self):
                return len(self.indices)
            def __getitem__(self, i):
                return self.base_data[self.indices[i]]
            def get_attributes(self, i):
                return self.base_data.get_attributes(self.indices[i])
        
        client_mm = MultimodalDatasetWrapper(SubsetMultimodalWrapper(train_data, client_subset))
        
        # Apply attack to malicious clients
        if attack and client_id == 0:
            client_mm = attack.poison_data(client_mm)
            logger.info(f"Client {client_id} POISONED with {attack_name}")
        
        loader = DataLoader(client_mm, batch_size=config["batch_size"], shuffle=True, num_workers=4, pin_memory=True)
        client_loaders.append(loader)
    
    # Test loader
    test_loader = DataLoader(test_mm, batch_size=config["batch_size"], shuffle=False, num_workers=4, pin_memory=True)
    
    # Get defense config
    defense_cfg = DEFENSES[defense_name]
    defense = None
    if defense_cfg.get("enabled", False):
        try:
            defense = get_defense(defense_cfg["type"], defense_cfg)
            logger.info(f"Using defense: {defense_name}")
        except Exception as e:
            logger.warning(f"Could not create defense {defense_name}: {e}. Using FedAvg.")
    
    # Federated training simulation
    global_params = [p.data.clone() for p in model.parameters()]
    
    for round_num in range(config["num_rounds"]):
        client_updates = []
        
        for client_id, loader in enumerate(client_loaders):
            # Load global model
            for p, gp in zip(model.parameters(), global_params):
                p.data.copy_(gp)
            
            optimizer = torch.optim.Adam(model.parameters(), lr=config["learning_rate"])
            
            # Train
            update = train_multimodal_client(
                model, loader, optimizer, device, config["local_epochs"]
            )
            client_updates.append(update)
        
        # Aggregate with defense or FedAvg
        if defense is not None:
            try:
                num_examples = [len(loader.dataset) for loader in client_loaders]
                aggregated = defense.aggregate(client_updates, num_examples)
                for i in range(len(global_params)):
                    global_params[i] = aggregated[i]
            except Exception as e:
                logger.warning(f"Defense failed: {e}. Falling back to FedAvg.")
                for i in range(len(global_params)):
                    stacked = torch.stack([u[i] for u in client_updates])
                    global_params[i] = stacked.mean(dim=0)
        else:
            # FedAvg
            for i in range(len(global_params)):
                stacked = torch.stack([u[i] for u in client_updates])
                global_params[i] = stacked.mean(dim=0)
        
        # Evaluate
        for p, gp in zip(model.parameters(), global_params):
            p.data.copy_(gp)
        
        acc = evaluate_multimodal(model, test_loader, device, mode='fused')
        if (round_num + 1) % 10 == 0 or round_num == 0:
            logger.info(f"Round {round_num+1}: Accuracy={acc:.4f}")
    
    # Final accuracy
    main_accuracy = evaluate_multimodal(model, test_loader, device, mode='fused')
    
    # Compute ASR for different trigger modes
    asr_image = 0.0
    asr_attr = 0.0
    asr_both = 0.0
    
    if attack and hasattr(attack, 'create_triggered_test_set'):
        target_class = attack_cfg.get("target_class", 0)
        
        # ASR with image trigger only
        try:
            triggered = attack.create_triggered_test_set(test_mm, trigger_mode="image")
            triggered_loader = DataLoader(triggered, batch_size=config["batch_size"])
            asr_image = compute_multimodal_asr(model, triggered_loader, target_class, device)
        except:
            pass
        
        # ASR with attribute trigger only
        try:
            triggered = attack.create_triggered_test_set(test_mm, trigger_mode="attribute")
            triggered_loader = DataLoader(triggered, batch_size=config["batch_size"])
            asr_attr = compute_multimodal_asr(model, triggered_loader, target_class, device)
        except:
            pass
        
        # ASR with both triggers
        try:
            triggered = attack.create_triggered_test_set(test_mm, trigger_mode="both")
            triggered_loader = DataLoader(triggered, batch_size=config["batch_size"])
            asr_both = compute_multimodal_asr(model, triggered_loader, target_class, device)
        except:
            pass
    
    training_time = time.time() - start_time
    
    return CrossModalResult(
        attack=attack_name,
        defense=defense_name,
        distribution=distribution,
        seed=seed,
        main_accuracy=main_accuracy,
        asr_image_only=asr_image,
        asr_attr_only=asr_attr,
        asr_both=asr_both,
        training_time=training_time
    )


def run_all_crossmodal_experiments(
    config: dict,
    results_dir: str
) -> List[AggregatedCrossModalResult]:
    """Run all cross-modal experiment combinations."""
    
    os.makedirs(results_dir, exist_ok=True)
    
    experiments = []
    
    # Build experiment matrix
    for attack in CROSSMODAL_ATTACKS.keys():
        for defense in DEFENSES.keys():  # Test all defenses
            for dist in ["iid", "noniid"]:
                experiments.append((attack, defense, dist))
    
    total_runs = len(experiments) * len(config["seeds"])
    
    print(f"\n{'='*60}")
    print("CROSS-MODAL BACKDOOR EXPERIMENTS")
    print(f"{'='*60}")
    print(f"Attacks: {list(CROSSMODAL_ATTACKS.keys())}")
    print(f"Seeds: {len(config['seeds'])}")
    print(f"Total runs: {total_runs}")
    print(f"{'='*60}\n")
    
    all_results = []
    aggregated = []
    completed = 0
    start_time = time.time()
    
    for attack, defense, dist in experiments:
        seed_results = []
        
        for seed in config["seeds"]:
            completed += 1
            elapsed = time.time() - start_time
            eta = (elapsed / completed) * (total_runs - completed) if completed > 0 else 0
            
            print(f"[{completed}/{total_runs}] {attack}+{defense} | {dist} | seed={seed} | ETA: {eta/60:.1f}min")
            
            try:
                result = run_crossmodal_experiment(
                    attack, defense, dist, seed, config
                )
                seed_results.append(result)
                all_results.append(asdict(result))
                
                print(f"  → Acc: {result.main_accuracy*100:.2f}%")
                print(f"  → ASR (img/attr/both): {result.asr_image_only*100:.1f}% / "
                      f"{result.asr_attr_only*100:.1f}% / {result.asr_both*100:.1f}%")
                
            except Exception as e:
                logger.error(f"Error: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        if seed_results:
            accs = [r.main_accuracy for r in seed_results]
            agg = AggregatedCrossModalResult(
                attack=attack,
                defense=defense,
                distribution=dist,
                mean_accuracy=np.mean(accs),
                std_accuracy=np.std(accs, ddof=1) if len(accs) > 1 else 0.0,
                mean_asr_image=np.mean([r.asr_image_only for r in seed_results]),
                mean_asr_attr=np.mean([r.asr_attr_only for r in seed_results]),
                mean_asr_both=np.mean([r.asr_both for r in seed_results]),
                num_seeds=len(seed_results)
            )
            aggregated.append(agg)
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    with open(os.path.join(results_dir, f"crossmodal_results_{timestamp}.json"), 'w') as f:
        json.dump(all_results, f, indent=2)
    
    with open(os.path.join(results_dir, f"crossmodal_aggregated_{timestamp}.json"), 'w') as f:
        json.dump([asdict(r) for r in aggregated], f, indent=2)
    
    print(f"\nResults saved to: {results_dir}")
    
    return aggregated


def print_summary(aggregated: List[AggregatedCrossModalResult]):
    """Print summary table."""
    print("\n" + "="*80)
    print("CROSS-MODAL EXPERIMENT SUMMARY")
    print("="*80)
    print(f"{'Attack':<20} {'Dist':<8} {'Accuracy':<15} {'ASR-Img':<10} {'ASR-Attr':<10} {'ASR-Both':<10}")
    print("-"*80)
    
    for r in aggregated:
        print(f"{r.attack:<20} {r.distribution:<8} "
              f"{r.mean_accuracy*100:.2f}±{r.std_accuracy*100:.2f}  "
              f"{r.mean_asr_image*100:.1f}%      "
              f"{r.mean_asr_attr*100:.1f}%      "
              f"{r.mean_asr_both*100:.1f}%")
    
    print("="*80)


def main():
    parser = argparse.ArgumentParser(description="Cross-Modal Backdoor Experiments")
    parser.add_argument("--quick", action="store_true", help="Quick test run")
    parser.add_argument("--output", type=str, default="./experiments/crossmodal_results",
                       help="Output directory")
    args = parser.parse_args()
    
    config = QUICK_CONFIG if args.quick else CROSSMODAL_CONFIG
    
    aggregated = run_all_crossmodal_experiments(config, args.output)
    print_summary(aggregated)
    
    print("\n[DONE] Cross-modal experiments complete!")


if __name__ == "__main__":
    main()
