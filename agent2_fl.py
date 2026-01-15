import flwr as fl
from flwr.common import Context
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

import time
from models.simple_cnn import SimpleCNN

DATA_DIR = "data/data_agent2"
BATCH_SIZE = 16
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# -----------------------------------
# Lazy Dataset Loading
# -----------------------------------
def load_data():
    print("Loading dataset...")

    transform = transforms.Compose([
        transforms.Resize((64, 64)),
        transforms.ToTensor(),
        transforms.Normalize((0.5, 0.5, 0.5), (0.5, 0.5, 0.5))
    ])

    dataset = datasets.ImageFolder(DATA_DIR, transform=transform)
    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
        pin_memory=False
    )

    print(f"Dataset loaded: {len(dataset)} images")
    return loader, len(dataset)

# -----------------------------------
# Flower Client
# -----------------------------------
class Agent2Client(fl.client.NumPyClient):
    def __init__(self):
        self.model = SimpleCNN(num_classes=2).to(DEVICE)
        self.criterion = nn.CrossEntropyLoss()
        self.optimizer = optim.Adam(self.model.parameters(), lr=0.001)

        # lazy-loaded dataset
        self.trainloader = None
        self.num_examples = None

    def _load_if_needed(self):
        if self.trainloader is None:
            self.trainloader, self.num_examples = load_data()

    def get_parameters(self, config=None):
        return [p.detach().cpu().numpy() for p in self.model.parameters()]

    def fit(self, parameters, config=None):
        # Load global weights
        for p, new_p in zip(self.model.parameters(), parameters):
            p.data = torch.tensor(new_p, dtype=torch.float32).to(DEVICE)

        # Lazy load dataset
        self._load_if_needed()

        # Train 1 epoch
        self.model.train()
        running_loss = 0.0
        for images, labels in self.trainloader:
            images, labels = images.to(DEVICE), labels.to(DEVICE)
            self.optimizer.zero_grad()
            outputs = self.model(images)
            loss = self.criterion(outputs, labels)
            loss.backward()
            self.optimizer.step()
            running_loss += loss.item() * images.size(0)

        avg_loss = running_loss / self.num_examples
        return self.get_parameters(), self.num_examples, {"loss": avg_loss}

    def evaluate(self, parameters, config=None):
        for p, new_p in zip(self.model.parameters(), parameters):
            p.data = torch.tensor(new_p, dtype=torch.float32).to(DEVICE)

        self._load_if_needed()

        self.model.eval()
        correct, total = 0, 0
        running_loss = 0.0
        with torch.no_grad():
            for images, labels in self.trainloader:
                images, labels = images.to(DEVICE), labels.to(DEVICE)
                outputs = self.model(images)
                loss = self.criterion(outputs, labels)
                running_loss += loss.item() * images.size(0)
                _, predicted = torch.max(outputs.data, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()

        avg_loss = running_loss / self.num_examples
        accuracy = correct / total

        # ---------- PRINT ACCURACY ----------
        print(f"[Agent 2] Evaluation accuracy: {accuracy:.4f}")

        return float(avg_loss), self.num_examples, {"accuracy": accuracy}

# -----------------------------------
# Start Client
# -----------------------------------
if __name__ == "__main__":
    print("Agent 2 FL client running...")

    client = Agent2Client()

    # Connect normally to the FL server

    fl.client.start_client(
        server_address="localhost:8080",
        client_fn=lambda cid: client.to_client()
    )

    # ======================================================
    # AFTER TRAINING ENDS → KEEP CLIENT ALIVE FOREVER
    # ======================================================
    print("\n=== FL rounds finished, Agent 2 will now stay alive indefinitely ===\n")

    while True:
        time.sleep(3600)  # sleep for 1 hour to keep the process alive
