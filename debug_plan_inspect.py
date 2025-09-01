from file_operations import apply_json_to_fs
import tempfile, json, os

data = [{"name":"proj","type":"folder","children":[{"name":"readme.txt","type":"file"},{"name":"src","type":"folder","children":[{"name":"main.py","type":"file"}]}]}]
json_str = json.dumps(data)
with tempfile.TemporaryDirectory() as target:
    # create extra
    open(os.path.join(target, 'old.txt'), 'w').close()
    report = apply_json_to_fs(json_str, target, dry_run=True)
    print('planned count:', len(report.get('planned', [])))
    for p in report.get('planned', []):
        print('PLANNED:', p)
    print('--- target listing ---')
    for root, dirs, files in os.walk(target):
        print(root, dirs, files)
