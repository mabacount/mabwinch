import json
import tempfile
import shutil
import os
from file_operations import apply_json_to_fs

# Create a temporary target directory to simulate an existing filesystem
target_dir = tempfile.mkdtemp(prefix='aw_test_target_')
print('Target dir:', target_dir)

# Create an existing file to see deletion planned (optional)
with open(os.path.join(target_dir, 'old_file.txt'), 'w', encoding='utf-8') as f:
    f.write('old')

# Desired JSON: a folder with one file and a root-level file
sample = [
    {"name": "new_folder", "type": "folder", "children": [
        {"name": "a.txt", "type": "file"}
    ]},
    {"name": "rootfile.txt", "type": "file"}
]

json_input = json.dumps(sample)

# Run dry-run
report = apply_json_to_fs(json_input, target_dir, dry_run=True)
print(json.dumps(report, indent=2, ensure_ascii=False))

# Clean up
shutil.rmtree(target_dir)
print('Cleaned up target dir.')
