from flask import Flask, render_template, jsonify, request
import subprocess
import platform
import socket
import threading
import time
import json
import os
import random

app = Flask(__name__)

# Constants
DB_FILE = 'vms_data.json'
HISTORY_LIMIT = 20

# Initial data if file doesn't exist
DEFAULT_VMS = [
    {"id": 1, "name": "Web Server (Linux)", "ip": "127.0.0.1", "os": "Ubuntu 22.04", "type": "Production"},
    {"id": 2, "name": "Database Server", "ip": "8.8.8.8", "os": "CentOS 7", "type": "Staging"},
]

# State
vms_list = []
history = {} # {vm_id: [latency_data]}
resource_history = {} # {vm_id: [usage_data]}

def load_data():
    global vms_list
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f:
            vms_list = json.load(f)
    else:
        vms_list = DEFAULT_VMS
        save_data()

def save_data():
    with open(DB_FILE, 'w') as f:
        json.dump(vms_list, f)

def ping_vm(ip):
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    command = ['ping', param, '1', ip]
    start_time = time.time()
    try:
        output = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=2)
        latency = round((time.time() - start_time) * 1000, 2)
        return output.returncode == 0, latency
    except:
        return False, 0

def check_port(ip, port):
    try:
        with socket.create_connection((ip, port), timeout=0.5):
            return True
    except:
        return False

# Mock resource simulation (since we can't easily check remote VM internal resources without agents)
def get_mock_resources(vm_id, is_online):
    if not is_online:
        return {"cpu": 0, "ram": 0, "disk": 0}
    
    # Simulate some fluctuation
    cpu = random.randint(10, 95)
    ram = random.randint(20, 90)
    disk = random.randint(40, 98) # High disk to trigger notification demo
    
    return {"cpu": cpu, "ram": ram, "disk": disk}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    results = []
    for vm in vms_list:
        vm_id = str(vm['id'])
        is_online, latency = ping_vm(vm['ip'])
        resources = get_mock_resources(vm_id, is_online)
        
        # Update History
        if vm_id not in history: history[vm_id] = []
        if vm_id not in resource_history: resource_history[vm_id] = []
        
        history[vm_id].append(latency if is_online else 0)
        resource_history[vm_id].append(resources)
        
        # Trim history
        if len(history[vm_id]) > HISTORY_LIMIT: history[vm_id].pop(0)
        if len(resource_history[vm_id]) > HISTORY_LIMIT: resource_history[vm_id].pop(0)

        results.append({
            **vm,
            "status": "Online" if is_online else "Offline",
            "latency": latency,
            "resources": resources,
            "history": history[vm_id],
            "services": {
                "ssh": check_port(vm['ip'], 22) if is_online else False,
                "http": check_port(vm['ip'], 80) if is_online else False
            }
        })
    return jsonify(results)

@app.route('/api/vms', methods=['POST'])
def add_vm():
    data = request.json
    new_vm = {
        "id": int(time.time()),
        "name": data.get('name', 'Unnamed VM'),
        "ip": data.get('ip', '127.0.0.1'),
        "os": data.get('os', 'Unknown'),
        "type": data.get('type', 'Other')
    }
    vms_list.append(new_vm)
    save_data()
    return jsonify({"status": "success", "vm": new_vm})

@app.route('/api/vms/<int:vm_id>', methods=['DELETE'])
def delete_vm(vm_id):
    global vms_list
    vms_list = [vm for vm in vms_list if vm['id'] != vm_id]
    save_data()
    return jsonify({"status": "success"})

if __name__ == '__main__':
    load_data()
    app.run(debug=True, port=8000)
