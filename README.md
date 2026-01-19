# Vortex VM Sentinel

A modern, simple, and beautiful VM monitoring application built with Python (Flask) and a high-end dashboard interface.

## Features
- **Real-time Monitoring**: Automatically checks VM status every 10 seconds.
- **Connectivity Check**: Uses Ping to verify if the VM is reachable.
- **Service Verification**: Checks if critical ports (SSH, HTTP) are open.
- **Premium Design**: Dark mode, glassmorphism, and smooth animations.

## Setup Instructions

1. **Install Dependencies**:
   ```bash
   pip install flask psutil flask-cors
   ```

2. **Run the Application**:
   ```bash
   python app.py
   ```

3. **Access the Dashboard**:
   Open your browser and navigate to `http://127.0.0.1:8000`

## Configuration
To monitor your own VMs, edit the `VMS` list in `app.py`:
```python
VMS = [
    {"id": 1, "name": "Your VM Name", "ip": "1.2.3.4", "os": "Linux", "type": "Production"},
]
```
