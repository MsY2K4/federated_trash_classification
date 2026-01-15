# Federated Learning Smart Trash Classification

## Project Overview

This project implements a **privacy-preserving smart bin system** using **federated learning** with Flower.  
It classifies waste items as **recyclable** or **non-recyclable** based on images. The system simulates real-world smart bins with:

- **Two bins** (recyclable & non-recyclable)  
- **Visual feedback**: green light for correct placement, red light for incorrect placement  
- **Bin lid simulation**: only opens for correct category  

Each smart bin is represented by an **agent** that trains a **local CNN model** on its own dataset. The server aggregates model updates to create a **global model**, which is then used for predictions in a **web interface**.

This system demonstrates **federated learning in practice**, enabling decentralized training while **protecting data privacy**.

---

## Dataset

The dataset contains **household waste images** from combined sources:

- Waste Classification Dataset – Solid Household Waste  
- TrashNet  

The dataset includes:

| Class | Number of Images |
|-------|-----------------|
| Recyclable | 13,117 |
| Non-Recyclable | 14,103 |

> **Note:** The dataset is not included in this repository due to size (~27k images).  
> Please download it from the link below and extract it into your project folder:  

**Dataset Link:** [\[Recyclonet\]](https://www.kaggle.com/datasets/younesmoustaquim/recyclonet)

The folder structure should be:

```bash
data/
├── agent1_data/
│   ├── recyclable/
│   └── non_recyclable/
├── agent2_data/
│   ├── recyclable/
│   └── non_recyclable/
```
## Installation

1. Clone the repository:

```bash
git clone https://github.com/yourusername/federated-trash-classification.git
cd federated-trash-classification
```


2. Clone the repository:

Install required packages:
```bash
pip install -r requirements.txt
```
3. Running the Project

You can run the system step by step:

Start the Flower server:

```bash
python fl_server.py
```

Start the agents:

```bash
python agent1_fl.py
python agent2_fl.py
```

Start the web application to test predictions:

```bash
python app.py
```
OR Run everything automatically:

```bash
python run_all.py
```

This script will:

Start the server

Start both agents

Launch the web interface
