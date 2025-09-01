import os
import json
import tempfile
import shutil
import sys

from file_operations import apply_json_to_fs


def make_sample_json():
    # root children: a file and a folder with one file
    data = [
        {"name": "readme.txt", "type": "file"},
        {"name": "docs", "type": "folder", "children": [
            {"name": "index.md", "type": "file"}
        ]}
    ]
    return json.dumps(data)


def run_test():
    js = make_sample_json()

    # Dry-run against an empty directory -> expect two creates (readme.txt, docs/index.md) and one folder
    with tempfile.TemporaryDirectory() as target:
        report = apply_json_to_fs(js, target, dry_run=True)
        planned = report.get('planned', [])
        rels = sorted([p.get('rel').replace('\\', '/') for p in planned])
        # We expect at least readme.txt and docs and docs/index.md as planned creates
        expected = set(['readme.txt', 'docs', 'docs/index.md'])
        if not expected.issubset(set(rels)):
            print('FAILED: dry-run planned does not include expected paths; got:', rels)
            sys.exit(2)
        print('dry-run planned OK:', rels)

    # Now create a real target with a conflicting file to exercise replace/delete behavior
    with tempfile.TemporaryDirectory() as target:
        # create an extra file that should be deleted by apply
        extra = os.path.join(target, 'old.txt')
        with open(extra, 'w', encoding='utf-8') as f:
            f.write('old')

        # Also create a file that will be replaced (same name as readme.txt but different content)
        rd = os.path.join(target, 'readme.txt')
        with open(rd, 'w', encoding='utf-8') as f:
            f.write('stale')

        # Apply for real
        report_apply = apply_json_to_fs(js, target, dry_run=False, backup=True)
        errors = report_apply.get('errors', [])
        executed = report_apply.get('executed', [])
        if errors:
            print('FAILED: apply reported errors:', errors)
            sys.exit(3)

        # Check files exist
        need = [os.path.join(target, 'readme.txt'), os.path.join(target, 'docs', 'index.md')]
        for p in need:
            if not os.path.exists(p):
                print('FAILED: expected path missing after apply:', p)
                sys.exit(4)

        # backup dir should exist (for deleted/moved items)
        backups = [d for d in os.listdir(target) if d.startswith('.aw_backup_')]
        if not backups:
            print('FAILED: no backup directory found in target after apply')
            sys.exit(5)

        print('PASS: apply end-to-end; executed actions:', [e.get('rel') for e in executed])


if __name__ == '__main__':
    run_test()
import os
import tempfile
import json
from file_operations import apply_json_to_fs


def make_sample_json():
    # desired: a folder 'proj' with a file 'readme.txt' and a nested folder 'src' with 'main.py'
    data = [
        {"name": "proj", "type": "folder", "children": [
            {"name": "readme.txt", "type": "file"},
            {"name": "src", "type": "folder", "children": [
                {"name": "main.py", "type": "file"}
            ]}
        ]}
    ]
    return json.dumps(data)


def run_test():
    json_str = make_sample_json()

    with tempfile.TemporaryDirectory() as target:
        # create an initial different state: empty directory with an extra file
        extra_file = os.path.join(target, 'old.txt')
        with open(extra_file, 'w', encoding='utf-8') as f:
            f.write('legacy')

        # dry-run should plan to create proj/... and delete old.txt
        report = apply_json_to_fs(json_str, target, dry_run=True)
        planned_rels = {p.get('rel') for p in report.get('planned', [])}
        assert 'proj' in {os.path.normpath(r).split(os.sep)[0] for r in planned_rels}
        assert any('old.txt' in r for r in planned_rels)

        print('Dry-run planned items:', report.get('planned'))

        # now apply for real
        exec_report = apply_json_to_fs(json_str, target, dry_run=False, backup=True)
        print('Executed actions:', exec_report.get('executed'))
        assert os.path.isdir(os.path.join(target, 'proj'))
        assert os.path.isfile(os.path.join(target, 'proj', 'readme.txt'))
        assert os.path.isfile(os.path.join(target, 'proj', 'src', 'main.py'))

        # ensure old.txt is gone (moved to backup)
        assert not os.path.exists(extra_file)

        print('PASS: end-to-end apply created files and removed old files (backup present).')


if __name__ == '__main__':
    run_test()
