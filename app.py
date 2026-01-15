from flask import Flask, render_template, request, jsonify
import os, json, io, base64
from PIL import Image
import torch
import torchvision.transforms as transforms
from models.simple_cnn import SimpleCNN
from werkzeug.utils import secure_filename
import time
from datetime import datetime

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads/'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

STATUS_FILE = "training_status.json"
CLIENT_HISTORY_FILE = "client_history.json"

# Transform for input images
transform = transforms.Compose([
    transforms.Resize((64, 64)),
    transforms.ToTensor(),
    transforms.Normalize((0.5, 0.5, 0.5), (0.5, 0.5, 0.5))
])

def load_client_history():
    """Load or initialize client history"""
    if os.path.exists(CLIENT_HISTORY_FILE):
        try:
            with open(CLIENT_HISTORY_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {'agent1': [], 'agent2': []}

def save_client_history(client_id, loss, status):
    """Save client performance history"""
    history = load_client_history()
    agent_key = 'agent1' if client_id == 0 else 'agent2'
    
    history[agent_key].append({
        'timestamp': datetime.now().isoformat(),
        'loss': loss,
        'status': status,
        'round': len(history[agent_key]) + 1
    })
    
    # Keep only last 10 entries
    if len(history[agent_key]) > 10:
        history[agent_key] = history[agent_key][-10:]
    
    with open(CLIENT_HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)

@app.route('/')
def index():
    """Render main dashboard page"""
    return render_template('index.html')


@app.route('/classify', methods=['POST'])
def classify():
    """Classify an uploaded image using the global model"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No image selected'}), 400

        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(file.filename))
        file.save(file_path)

        img = Image.open(file_path).convert('RGB')
        img_tensor = transform(img).unsqueeze(0)

        if not os.path.exists('global_model.pth'):
            return jsonify({'error': 'Global model not trained yet'}), 400

        model = SimpleCNN(num_classes=2)
        model.load_state_dict(torch.load('global_model.pth', map_location='cpu'))
        model.eval()

        with torch.no_grad():
            outputs = model(img_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            _, predicted = torch.max(outputs, 1)

        prediction = predicted.item()
        confidence = float(probabilities[0][prediction] * 100)

        bin_type = request.form.get('bin_type', 'recyclable')
        expected_bin = 1 if bin_type == 'recyclable' else 0
        is_correct = prediction == expected_bin

        buffered = io.BytesIO()
        img.save(buffered, format="JPEG")
        img_str = base64.b64encode(buffered.getvalue()).decode()

        return jsonify({
            'success': True,
            'prediction': 'recyclable' if prediction == 1 else 'non-recyclable',
            'confidence': round(confidence, 2),
            'is_correct': is_correct,
            'image_data': f"data:image/jpeg;base64,{img_str}",
            'message': 'Correct bin!' if is_correct else 'Wrong bin! Please use the other bin.'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/get_training_status', methods=['GET'])
def get_training_status():
    """
    Return live training status from JSON written by Flower server
    """
    # Default template
    status_template = {
        'round': 0,
        'global_accuracy': None,
        'agents': {
            'agent1': {'status': 'offline', 'loss': None, 'accuracy': None, 'history': []},
            'agent2': {'status': 'offline', 'loss': None, 'accuracy': None, 'history': []}
        },
        'master': {'status': 'online'},
        'last_update': None,
        'timestamp': datetime.now().isoformat()
    }

    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, 'r') as f:
                data = json.load(f)
            
            # Update basic fields
            current_round = data.get('round', 0)
            status_template['round'] = current_round
            status_template['global_accuracy'] = data.get('global_accuracy')
            
            # Get file modification time
            file_mtime = os.path.getmtime(STATUS_FILE)
            status_template['last_update'] = datetime.fromtimestamp(file_mtime).strftime('%H:%M:%S')
            
            # Load client history
            client_history = load_client_history()
            status_template['agents']['agent1']['history'] = client_history.get('agent1', [])
            status_template['agents']['agent2']['history'] = client_history.get('agent2', [])
            
            # Process each client from the JSON
            clients = data.get('clients', [])
            
            for client in clients:
                client_id = client.get('client_id')
                client_status = client.get('status', 'offline')
                client_loss = client.get('loss')
                
                # Map client_id to agent
                if client_id == 0:
                    status_template['agents']['agent1']['status'] = client_status
                    if client_loss is not None:
                        status_template['agents']['agent1']['loss'] = round(client_loss, 4)
                        # Save to history
                        save_client_history(0, client_loss, client_status)
                elif client_id == 1:
                    status_template['agents']['agent2']['status'] = client_status
                    if client_loss is not None:
                        status_template['agents']['agent2']['loss'] = round(client_loss, 4)
                        # Save to history
                        save_client_history(1, client_loss, client_status)
            

            for agent_key in ['agent1', 'agent2']:
                agent = status_template['agents'][agent_key]
                if agent['loss'] is not None:
                    estimated_acc = max(0, min(1, 1 - (agent['loss'] / 2)))
                    agent['accuracy'] = round(estimated_acc * 100, 2)
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"[ERROR] Failed to parse status file: {e}")
    
    return jsonify(status_template)


@app.route('/get_client_history', methods=['GET'])
def get_client_history():
    """Get historical data for clients"""
    agent = request.args.get('agent', 'agent1')
    
    history = load_client_history()
    agent_history = history.get(agent, [])
    
    # Format for charts
    labels = [f"Round {item['round']}" for item in agent_history]
    losses = [item['loss'] for item in agent_history]
    statuses = [1 if item['status'] == 'online' else 0 for item in agent_history]
    
    return jsonify({
        'labels': labels,
        'losses': losses,
        'statuses': statuses,
        'count': len(agent_history)
    })


@app.route('/reset_training', methods=['POST'])
def reset_training():
    """Reset training status (for testing)"""
    default_status = {
        'round': 0,
        'global_accuracy': None,
        'clients': [],
        'timestamp': datetime.now().isoformat()
    }
    
    with open(STATUS_FILE, 'w') as f:
        json.dump(default_status, f, indent=2)
    
    # Also reset history
    with open(CLIENT_HISTORY_FILE, 'w') as f:
        json.dump({'agent1': [], 'agent2': []}, f, indent=2)
    
    return jsonify({'success': True, 'message': 'Training status reset'})


@app.route('/test_status_update', methods=['POST'])
def test_status_update():
    """Test endpoint to update status with sample data"""
    test_data = {
        'round': 2,
        'global_accuracy': 0.87,
        'clients': [
            {
                'client_id': 0,
                'loss': 0.35,
                'status': 'online'
            },
            {
                'client_id': 1,
                'loss': 0.42,
                'status': 'online'
            }
        ]
    }
    
    with open(STATUS_FILE, 'w') as f:
        json.dump(test_data, f, indent=2)
    
    return jsonify({
        'success': True,
        'message': 'Test status updated',
        'data': test_data
    })


@app.route('/train_model', methods=['POST'])
def train_model():
    """Placeholder route: instruct user to start Flower server"""
    return jsonify({
        'success': True,
        'message': 'Start the Flower server separately using fl_server.py'
    })


if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True, port=5000)