import os
import json
import fnmatch
from typing import List, Dict, Any

def load_gitignore(root_path: str) -> List[str]:
    """
    Attempts to load .gitignore patterns from the root path.
    Returns a list of patterns.
    """
    gitignore_path = os.path.join(root_path, '.gitignore')
    patterns = [
        '.git', '__pycache__', '*.pyc', 'node_modules', 
        '.DS_Store', 'venv', '.env'
    ] # Default ignores
    
    if os.path.exists(gitignore_path):
        try:
            with open(gitignore_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        patterns.append(line)
        except Exception as e:
            print(f"Warning: Could not read .gitignore: {e}")
            
    return patterns

def should_ignore(path: str, root_path: str, patterns: List[str]) -> bool:
    """
    Checks if a file path matches any of the ignore patterns.
    """
    rel_path = os.path.relpath(path, root_path)
    name = os.path.basename(path)
    
    for pattern in patterns:
        # Check both the filename and the relative path
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(rel_path, pattern):
            return True
        # Handle directory matching (e.g., 'dist/')
        if pattern.endswith('/') and fnmatch.fnmatch(rel_path + '/', pattern):
            return True
            
    return False

def index_codebase(root_path: str) -> Dict[str, Any]:
    """
    Walks the directory and builds an index of text files.
    """
    index_data = {
        "project_root": root_path,
        "files": []
    }
    
    ignore_patterns = load_gitignore(root_path)
    
    print(f"Indexing codebase at: {root_path}")
    
    for dirpath, dirnames, filenames in os.walk(root_path):
        # Filter directories in-place to prevent walking into ignored folders
        dirnames[:] = [d for d in dirnames if not should_ignore(os.path.join(dirpath, d), root_path, ignore_patterns)]
        
        for filename in filenames:
            full_path = os.path.join(dirpath, filename)
            
            if should_ignore(full_path, root_path, ignore_patterns):
                continue
                
            # Attempt to read file to determine if it's text and get stats
            try:
                file_stat = os.stat(full_path)
                
                # Skip large files (> 1MB) for content preview
                is_large = file_stat.st_size > 1_000_000
                
                content_preview = ""
                is_text = False
                
                # Simple heuristic to check for text files
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        if not is_large:
                            content = f.read()
                            content_preview = content[:200] # First 200 chars
                        is_text = True
                except UnicodeDecodeError:
                    is_text = False # Likely binary
                
                if is_text:
                    rel_path = os.path.relpath(full_path, root_path)
                    index_data["files"].append({
                        "path": rel_path,
                        "size_bytes": file_stat.st_size,
                        "preview": content_preview
                    })
                    
            except Exception as e:
                print(f"Error processing {filename}: {e}")

    return index_data

if __name__ == "__main__":
    # Change this to the path you want to index
    TARGET_DIR = "." 
    
    result = index_codebase(TARGET_DIR)
    
    output_file = "codebase_index.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        
    print(f"Indexing complete. Found {len(result['files'])} text files.")
    print(f"Index saved to {output_file}")
