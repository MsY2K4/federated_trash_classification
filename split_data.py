import os
import shutil
import random

SOURCE_DIR = "data"
AGENT1_DIR = "data_agent1"
AGENT2_DIR = "data_agent2"

def safe_make(path):
    if not os.path.exists(path):
        os.makedirs(path)

def split_dataset():
    # Create agent folders
    safe_make(AGENT1_DIR)
    safe_make(AGENT2_DIR)

    # Loop through each class folder
    for class_name in os.listdir(SOURCE_DIR):
        class_path = os.path.join(SOURCE_DIR, class_name)
        if not os.path.isdir(class_path):
            continue

        print(f"Processing class: {class_name}")

        # Create class directories inside agent1 and agent2
        agent1_class_dir = os.path.join(AGENT1_DIR, class_name)
        agent2_class_dir = os.path.join(AGENT2_DIR, class_name)
        safe_make(agent1_class_dir)
        safe_make(agent2_class_dir)

        # Get all images
        images = [
            f for f in os.listdir(class_path)
            if f.lower().endswith((".png", ".jpg", ".jpeg"))
        ]

        random.shuffle(images)
        split_idx = len(images) // 2

        agent1_imgs = images[:split_idx]
        agent2_imgs = images[split_idx:]

        # Copy files
        for img in agent1_imgs:
            shutil.copy(
                os.path.join(class_path, img),
                os.path.join(agent1_class_dir, img)
            )

        for img in agent2_imgs:
            shutil.copy(
                os.path.join(class_path, img),
                os.path.join(agent2_class_dir, img)
            )

        print(f"→ Agent1: {len(agent1_imgs)} images")
        print(f"→ Agent2: {len(agent2_imgs)} images")

    print("\n✔ DONE! Data is now federated properly.")
    print(f"Agent1 data: {AGENT1_DIR}")
    print(f"Agent2 data: {AGENT2_DIR}")

if __name__ == "__main__":
    split_dataset()
