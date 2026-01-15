import os
import json
import flwr as fl
import torch
import time
from models.simple_cnn import SimpleCNN
from flwr.common import parameters_to_ndarrays

GLOBAL_MODEL_PATH = "global_model.pth"
STATUS_FILE = "training_status.json"

class SaveModelStrategy(fl.server.strategy.FedAvg):
    def __init__(self, model_path=None, **kwargs):
        super().__init__(**kwargs)
        self.model_path = model_path
        self.global_model = SimpleCNN(num_classes=2)

        if model_path and os.path.exists(model_path):
            self.global_model.load_state_dict(torch.load(model_path))
            print(f"Loaded previous global model from {model_path}")

    def aggregate_fit(self, rnd, results, failures):
        """Aggregate fit metrics and save global model + client info."""
        aggregated, aggregated_metrics = super().aggregate_fit(rnd, results, failures)

        status = {
            "round": rnd,
            "global_accuracy": None,  # will be updated in evaluate
            "clients": []
        }

        # Add active clients
        for client_idx, (client_proxy, fit_res) in enumerate(results):
            client_loss = fit_res.metrics.get("loss") if fit_res.metrics else None
            status["clients"].append({
                "client_id": client_idx,
                "loss": client_loss,
                "status": "online"
            })

        # Add failed clients
        if failures:
            for failed_client in failures:
                status["clients"].append({
                    "client_id": str(failed_client),
                    "loss": None,
                    "status": "offline"
                })

        # Save global model
        if aggregated is not None:
            arrays = parameters_to_ndarrays(aggregated)
            state_dict = self.global_model.state_dict()
            for key, array in zip(state_dict.keys(), arrays):
                state_dict[key] = torch.tensor(array)
            self.global_model.load_state_dict(state_dict)
            torch.save(self.global_model.state_dict(), GLOBAL_MODEL_PATH)
            print(f"Saved global model at round {rnd} to {GLOBAL_MODEL_PATH}")

        # Write status JSON (accuracy still None for now)
        with open(STATUS_FILE, "w") as f:
            json.dump(status, f)

        return aggregated, aggregated_metrics

    def aggregate_evaluate(self, rnd, results, failures):
        """Aggregate evaluation metrics to compute global accuracy."""
        aggregated_loss, aggregated_metrics = super().aggregate_evaluate(rnd, results, failures)

        global_acc = aggregated_metrics.get("accuracy")

        # Load current status JSON
        if os.path.exists(STATUS_FILE):
            with open(STATUS_FILE, "r") as f:
                status = json.load(f)
        else:
            status = {"round": rnd, "clients": []}

        # Update global accuracy
        status["global_accuracy"] = global_acc

        # Save updated JSON
        with open(STATUS_FILE, "w") as f:
            json.dump(status, f)

        print(f"Round {rnd} global accuracy: {global_acc}")

        return aggregated_loss, aggregated_metrics


def start_fl_server():
    print("\n=== Flower Server STARTED ===\n")

    strategy = SaveModelStrategy(
        model_path=GLOBAL_MODEL_PATH,
        fraction_fit=1.0,
        min_fit_clients=2,
        min_available_clients=2,
        # -------------------------
        # ENABLE EVALUATION
        # -------------------------
        fraction_evaluate=1.0,
        min_evaluate_clients=2,
    )

    # Run normal fixed rounds

    fl.server.start_server(
        server_address="localhost:8080",
        config=fl.server.ServerConfig(num_rounds=25),
        strategy=strategy
    )

    # ======================================================
    # AFTER TRAINING FINISHES, KEEP SERVER ALIVE FOREVER
    # ======================================================
    print("\n=== Training finished, server will stay alive indefinitely ===\n")

    while True:
        time.sleep(3600)  # sleep 1 hour per loop


if __name__ == "__main__":
    start_fl_server()
