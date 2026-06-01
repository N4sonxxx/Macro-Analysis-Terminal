import os
import signal
import subprocess

def kill_port_5000():
    try:
        result = subprocess.check_output('netstat -ano | findstr :5000', shell=True).decode()
        for line in result.splitlines():
            if 'LISTENING' in line:
                parts = line.strip().split()
                pid = int(parts[-1])
                print(f"Killing PID {pid}")
                try:
                    os.kill(pid, signal.SIGTERM)
                except Exception as ex:
                    print(f"Could not kill {pid}: {ex}")
    except Exception as e:
        print(f"Error: {e}")

kill_port_5000()
