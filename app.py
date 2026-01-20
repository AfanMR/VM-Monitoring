from flask import Flask, render_template, jsonify, request
import subprocess
import platform
import socket
import time
import json
import os
import random
import PyPDF2

app = Flask(__name__)

# Constants
DB_FILE = 'vms_data.json'
PDF_FILE = 'report_storage_usage-1.pdf'
HISTORY_LIMIT = 20

# Default VMs with virtualization details
DEFAULT_VMS = [
    {
        "id": 1, 
        "name": "Web Server (Linux)", 
        "ip": "127.0.0.1", 
        "os": "Ubuntu 22.04 LTS",
        "type": "Production",
        "hypervisor": "VMware ESXi 8.0",
        "vcpu": 4,
        "memory_gb": 8,
        "disk_gb": 100,
        "state": "running",
        "uptime": "15d 4h 32m"
    },
    {
        "id": 2, 
        "name": "Database Server", 
        "ip": "8.8.8.8", 
        "os": "CentOS 7",
        "type": "Staging",
        "hypervisor": "Microsoft Hyper-V",
        "vcpu": 8,
        "memory_gb": 32,
        "disk_gb": 500,
        "state": "running",
        "uptime": "45d 12h 05m"
    },
]

vms_list = []
history = {}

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
        json.dump(vms_list, f, indent=2)

def extract_pdf_data():
    data = []
    if not os.path.exists(PDF_FILE):
        return data
    try:
        with open(PDF_FILE, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
            lines = text.split('\n')
            for line in lines:
                if "%" in line and ("TB" in line or "GB" in line):
                    parts = line.split()
                    if len(parts) >= 5:
                        percentage = "0"
                        capacity = "0"
                        usage = "0"
                        name = ""
                        for i, part in enumerate(parts):
                            if "%" in part:
                                percentage = part.replace("%", "")
                                if i > 0: usage = parts[i-1]
                                if i > 2: capacity = parts[i-2]
                                name = " ".join(parts[:i-2])
                                break
                        if name:
                            data.append({
                                "name": name,
                                "capacity": capacity + " TB",
                                "usage": usage + " TB",
                                "percentage": float(percentage)
                            })
    except Exception as e:
        print(f"PDF Error: {e}")
    return data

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

def get_mock_resources(vm_id, is_online):
    if not is_online:
        return {"cpu": 0, "ram": 0, "disk": 0}
    cpu = random.randint(10, 95)
    ram = random.randint(20, 90)
    disk = random.randint(30, 95)
    return {"cpu": cpu, "ram": ram, "disk": disk}

def generate_uptime():
    days = random.randint(1, 60)
    hours = random.randint(0, 23)
    mins = random.randint(0, 59)
    return f"{days}d {hours}h {mins}m"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    results = []
    storage_data = extract_pdf_data()
    
    for vm in vms_list:
        vm_id = str(vm['id'])
        is_online, latency = ping_vm(vm['ip'])
        resources = get_mock_resources(vm_id, is_online)
        
        if vm_id not in history: history[vm_id] = []
        history[vm_id].append(latency if is_online else 0)
        if len(history[vm_id]) > HISTORY_LIMIT: history[vm_id].pop(0)

        # VM State based on ping
        current_state = vm.get('state', 'running')
        if not is_online and current_state == 'running':
            current_state = 'unreachable'

        results.append({
            **vm,
            "status": "Online" if is_online else "Offline",
            "latency": latency,
            "resources": resources,
            "history": history[vm_id],
            "state": current_state,
            "hypervisor": vm.get('hypervisor', 'Unknown'),
            "vcpu": vm.get('vcpu', 2),
            "memory_gb": vm.get('memory_gb', 4),
            "disk_gb": vm.get('disk_gb', 50),
            "uptime": vm.get('uptime', generate_uptime())
        })
    
    return jsonify({
        "vms": results,
        "storage": storage_data
    })

@app.route('/api/vms', methods=['POST'])
def add_vm():
    data = request.json
    new_vm = {
        "id": int(time.time()),
        "name": data.get('name', 'Unnamed VM'),
        "ip": data.get('ip', '127.0.0.1'),
        "os": data.get('os', 'Unknown'),
        "type": data.get('type', 'Other'),
        "hypervisor": data.get('hypervisor', 'Generic Hypervisor'),
        "vcpu": int(data.get('vcpu', 2)),
        "memory_gb": int(data.get('memory_gb', 4)),
        "disk_gb": int(data.get('disk_gb', 50)),
        "state": "running",
        "uptime": "0d 0h 0m"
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

@app.route('/api/vms/<int:vm_id>/action', methods=['POST'])
def vm_action(vm_id):
    action = request.json.get('action', '')
    for vm in vms_list:
        if vm['id'] == vm_id:
            if action == 'start':
                vm['state'] = 'running'
                vm['uptime'] = '0d 0h 0m'
            elif action == 'stop':
                vm['state'] = 'stopped'
            elif action == 'restart':
                vm['state'] = 'running'
                vm['uptime'] = '0d 0h 0m'
            elif action == 'suspend':
                vm['state'] = 'suspended'
            save_data()
            return jsonify({"status": "success", "state": vm['state']})
    return jsonify({"status": "error", "message": "VM not found"}), 404

if __name__ == '__main__':
    load_data()
    app.run(debug=True, port=8000)
