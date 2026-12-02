"""Regenerates the two larger sample datasets (deterministic - same seed, same files).

medium_dataset : 25 nodes, 40 parcels, 30 km x 30 km city  -> realistic demo
large_dataset  : 300 nodes, 1000 parcels, 60 km x 60 km    -> STRESS TEST for runtime only

    python make_datasets.py
"""
from courier.io_utils import generate_raw, save_raw

if __name__ == "__main__":
    save_raw(generate_raw("medium_dataset", n_nodes=25, n_parcels=40, seed=7, capacity=60, area=30.0),
             "data/medium_dataset.json")
    save_raw(generate_raw("large_dataset", n_nodes=300, n_parcels=1000, seed=2026, capacity=300, area=60.0),
             "data/large_dataset.json")
    print("wrote data/medium_dataset.json and data/large_dataset.json")
