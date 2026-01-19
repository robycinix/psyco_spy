import os
import shutil
import glob
import random

def secure_delete(file_path: str, passes: int = 3):
    """
    Overwrites a file with random data before deleting it to prevent recovery.
    """
    if not os.path.exists(file_path):
        return

    length = os.path.getsize(file_path)
    
    with open(file_path, "br+") as f:
        for _ in range(passes):
            f.seek(0)
            f.write(os.urandom(length))
            
    os.remove(file_path)
    print(f"[+] Securely shredded: {file_path}")

def clean_session_artifacts(temp_dir: str = "./tmp", browser_cache_dir: str = None):
    """
    Cleans up temporary files and browser cache securely.
    """
    # 1. Clean explicit temp directory
    if os.path.exists(temp_dir):
        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                secure_delete(os.path.join(root, file))
        # After shredding files, remove empty dirs
        shutil.rmtree(temp_dir, ignore_errors=True)
        print(f"[+] Temp directory cleaned: {temp_dir}")
        
    # 2. Browser logic
    # Playwright ephemeral contexts clean up automatically on close.
    # If a persistent context was used, 'browser_cache_dir' should be passed here.
    if browser_cache_dir and os.path.exists(browser_cache_dir):
        # We might not be able to shred every browser cache file efficiently due to locks or size
        # Standard deletion might be the only practical validation unless strict requirements
        shutil.rmtree(browser_cache_dir, ignore_errors=True)
        print(f"[+] Browser session directory removed: {browser_cache_dir}")

if __name__ == "__main__":
    # Test
    with open("secret.txt", "w") as f:
        f.write("This is a secret.")
    secure_delete("secret.txt")
