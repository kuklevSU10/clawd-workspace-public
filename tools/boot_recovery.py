"""Boot Recovery Script - checks for unfinished work and crashed agents."""
import subprocess, json, sys, os
from datetime import datetime

def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, shell=True)
    try:
        return result.stdout.decode('utf-8', errors='replace').strip()
    except:
        return result.stdout.decode('cp1251', errors='replace').strip() if result.stdout else ""

def main():
    print("=== BOOT RECOVERY CHECK ===", flush=True)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
    
    # 1. OPS status
    print("\n[1] OPS Status:", flush=True)
    ops_status = run_cmd('python tools/ops.py status --compact')
    print(f"  {ops_status}", flush=True)
    
    # 2. Check for unfinished checkpoints
    print("\n[2] Unfinished checkpoints:", flush=True)
    ops_list = run_cmd('python tools/ops.py checkpoint list')
    if ops_list:
        lines = ops_list.split('\n')
        unfinished = [l for l in lines if 'next=' in l.lower() or 'NEXT' in l]
        if unfinished:
            print(f"  FOUND {len(unfinished)} unfinished:", flush=True)
            for l in unfinished:
                print(f"    {l}", flush=True)
        else:
            print("  All checkpoints completed.", flush=True)
    else:
        print("  No checkpoints found.", flush=True)
    
    # 3. Check watchdog log
    print("\n[3] Recent watchdog activity:", flush=True)
    log_path = os.path.join('memory', 'watchdog-log.md')
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        recent = lines[-5:] if len(lines) > 5 else lines
        for l in recent:
            print(f"  {l.rstrip()}", flush=True)
    else:
        print("  No watchdog log yet.", flush=True)
    
    print("\n=== RECOVERY CHECK COMPLETE ===", flush=True)

if __name__ == '__main__':
    main()
