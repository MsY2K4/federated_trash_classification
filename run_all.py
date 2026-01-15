# run_all.py
import subprocess
import time
import sys
import os

def run_command_in_new_terminal(command, title):
    if sys.platform == "win32":
        subprocess.Popen(f'start "{title}" cmd /k "{command}"', shell=True)
    elif sys.platform == "darwin":
        subprocess.Popen([
            'osascript', '-e',
            f'tell app "Terminal" to do script "{command}"'
        ])
    else:
        subprocess.Popen(['x-terminal-emulator', '-e', command])

def main():
    print("Starting Federated Trash Classification System with Flower...")
    os.makedirs('models', exist_ok=True)
    os.makedirs('static/uploads', exist_ok=True)

    # Install requirements
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])

    # Start Flower server
    print("Starting Flower Server (port 8080)...")
    run_command_in_new_terminal(f'{sys.executable} fl_server.py', 'Flower Server')
    time.sleep(3)  # wait for server to initialize

    # Start Agent 1 client
    print("Starting Agent 1 FL client...")
    run_command_in_new_terminal(f'{sys.executable} agent1_fl.py', 'Agent 1 Client')
    time.sleep(2)

    # Start Agent 2 client
    print("Starting Agent 2 FL client...")
    run_command_in_new_terminal(f'{sys.executable} agent2_fl.py', 'Agent 2 Client')
    time.sleep(2)

    # Start web app
    print("Starting Web Application (port 5000)...")
    if sys.platform == "win32":
        os.startfile('http://localhost:5000')
    elif sys.platform == "darwin":
        subprocess.Popen(['open', 'http://localhost:5000'])
    else:
        subprocess.Popen(['xdg-open', 'http://localhost:5000'])
    
    subprocess.run([sys.executable, 'app.py'])

if __name__ == '__main__':
    main()
