# file_operations.py
import os
import json
import shutil
import tempfile
import filecmp
from typing import Any  # <-- تغییر: Any از اینجا وارد می‌شود
from data_model import Node

def tree_from_path(path: str) -> Node:
    root_name = os.path.basename(path)
    root_node = Node(root_name, 'folder')
    root_node.is_expanded = True

    dir_map = {path: root_node}
    for dirpath, dirnames, filenames in os.walk(path):
        parent_node = dir_map[dirpath]
        
        for dirname in sorted(dirnames):
            dir_full_path = os.path.join(dirpath, dirname)
            folder_node = Node(dirname, 'folder')
            parent_node.add_child(folder_node)
            dir_map[dir_full_path] = folder_node
            
        for filename in sorted(filenames):
            file_node = Node(filename, 'file')
            parent_node.add_child(file_node)
            
    return root_node

def _node_to_dict(node: Node) -> dict[str, Any]:  # <-- تغییر: دقیق‌تر کردن نوع خروجی
    """تابع کمکی بازگشتی برای تبدیل یک گره به دیکشنری."""
    d: dict[str, Any] = {
        "name": node.name,
        "type": node.node_type
    }
    if node.node_type == 'comment':
        return d
        
    if node.children:
        d["children"] = [_node_to_dict(child) for child in node.children]
        
    return d

def tree_to_json(root_node: Node, indent: int = 2) -> str:
    if not root_node or not root_node.children:
        return json.dumps([], indent=indent)
        
    dict_list = [_node_to_dict(child) for child in root_node.children]
    return json.dumps(dict_list, indent=indent)

def _dict_to_node(d: dict, parent: Node):
    node_type = d.get("type", "file")
    node = Node(d["name"], node_type, parent)
    
    if "children" in d and node_type == "folder":
        for child_dict in d["children"]:
            _dict_to_node(child_dict, node)

def json_to_tree(json_string: str) -> Node:
    root_node = Node("root", "folder")
    try:
        data_list = json.loads(json_string)
        if not isinstance(data_list, list):
            raise ValueError("ریشه JSON باید یک لیست از گره‌ها باشد.")
            
        for item_dict in data_list:
            _dict_to_node(item_dict, root_node)
            
    except (json.JSONDecodeError, ValueError) as e:
        print(f"خطا در پارس کردن JSON: {e}")
        return Node("root", "folder")
        
    return root_node

def _build_fs_from_node(root_node: Node, target_path: str, format_manager: Any = None):
    """
    Build a directory tree on disk from a Node structure under target_path.

    If a format_manager is provided and it has default content paths for
    file extensions, those files will be copied as the initial content.
    """
    for child in root_node.children:
        child_path = os.path.join(target_path, child.name)
        if child.node_type == 'folder':
            os.makedirs(child_path, exist_ok=True)
            _build_fs_from_node(child, child_path, format_manager)
        elif child.node_type == 'file':
            try:
                os.makedirs(os.path.dirname(child_path), exist_ok=True)
            except Exception:
                # parent may be root
                pass
            try:
                # Attempt to source default content from format_manager if available
                used_default = False
                if format_manager is not None:
                    try:
                        _, ext = os.path.splitext(child.name)
                        fmt = format_manager.get_format_settings(ext)
                        if fmt:
                            default_path = fmt.get('default_content_path')
                            if default_path and os.path.exists(default_path):
                                shutil.copy2(default_path, child_path)
                                used_default = True
                            else:
                                # option: write provided inline default content
                                inline = fmt.get('default_content') if fmt else None
                                if inline:
                                    with open(child_path, 'w', encoding='utf-8') as f:
                                        f.write(inline)
                                        used_default = True
                    except Exception:
                        # ignore format manager issues here and create empty file
                        used_default = False

                if not used_default:
                    # create empty file
                    with open(child_path, 'w', encoding='utf-8') as f:
                        pass
            except Exception:
                # best-effort: ignore failures creating temporary desired state
                try:
                    with open(child_path, 'w', encoding='utf-8') as f:
                        pass
                except Exception:
                    pass

def _recursive_apply_changes(dcmp: filecmp.dircmp):
    """
    Recursively apply changes from a dircmp where left is source (desired)
    and right is destination (current). This function performs direct copies
    and deletions and should be called only when the caller intends to apply
    changes. It's kept internal; higher level logic handles dry-run and backups.
    """
    for name in dcmp.left_only:
        src_path = os.path.join(dcmp.left, name)
        dst_path = os.path.join(dcmp.right, name)
        if os.path.isdir(src_path):
            shutil.copytree(src_path, dst_path)
        else:
            shutil.copy2(src_path, dst_path)

    for name in dcmp.right_only:
        path_to_delete = os.path.join(dcmp.right, name)
        if os.path.isdir(path_to_delete):
            shutil.rmtree(path_to_delete)
        else:
            os.remove(path_to_delete)

    for sub_dcmp in dcmp.subdirs.values():
        _recursive_apply_changes(sub_dcmp)


def _safe_copy(src: str, dst: str, backup_dir: str | None = None) -> tuple[bool,str]:
    """Copy file or directory from src to dst. Returns (success,msg)."""
    try:
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
        return True, f"copied {src} -> {dst}"
    except Exception as e:
        # attempt to save to backup if requested
        try:
            if backup_dir:
                os.makedirs(backup_dir, exist_ok=True)
                bname = os.path.join(backup_dir, os.path.basename(dst))
                if os.path.isdir(src):
                    shutil.copytree(src, bname)
                else:
                    shutil.copy2(src, bname)
                return True, f"copied to backup {bname} due to error: {e}"
        except Exception:
            pass
        return False, str(e)


def _safe_remove(path: str, backup_dir: str | None = None) -> tuple[bool,str]:
    """Remove file or directory; optionally move to backup_dir instead of deleting."""
    try:
        if backup_dir:
            os.makedirs(backup_dir, exist_ok=True)
            target = os.path.join(backup_dir, os.path.basename(path))
            shutil.move(path, target)
            return True, f"moved to backup {target}"
        else:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return True, f"removed {path}"
    except FileNotFoundError:
        return True, f"not found (skipped) {path}"
    except Exception as e:
        return False, str(e)

def apply_json_to_fs(json_string: str, target_dir: str, *, dry_run: bool = True, backup: bool = True) -> dict:
    """
    Apply a JSON-described tree to `target_dir`.

    Parameters:
    - json_string: JSON string describing desired children of root.
    - target_dir: existing directory to reconcile.
    - dry_run: if True, do not modify disk; return a report of planned actions.
    - backup: if True (and dry_run is False), files/directories removed will be moved to a backup folder inside target_dir named '.aw_backup_TIMESTAMP'.

    Returns:
    A dict report containing planned or executed actions and any errors.
    """
    report: dict = {"planned": [], "errors": [], "executed": []}

    if not os.path.isdir(target_dir):
        raise FileNotFoundError(f"target directory '{target_dir}' does not exist.")

    desired_state_root = json_to_tree(json_string)

    with tempfile.TemporaryDirectory() as temp_dir:
        _build_fs_from_node(desired_state_root, temp_dir)
        dcmp = filecmp.dircmp(temp_dir, target_dir)

        # Walk the dircmp to build planned actions
        def _collect_planned(dcmp_local: filecmp.dircmp, rel_prefix: str = ""):
            # create/copy from left_only
            for name in dcmp_local.left_only:
                src = os.path.join(dcmp_local.left, name)
                dst = os.path.join(dcmp_local.right, name)
                report["planned"].append({"action": "create_or_update", "src": src, "dst": dst, "rel": os.path.join(rel_prefix, name)})
            # delete from right_only
            for name in dcmp_local.right_only:
                path = os.path.join(dcmp_local.right, name)
                report["planned"].append({"action": "delete", "path": path, "rel": os.path.join(rel_prefix, name)})
            # differing files
            for name in dcmp_local.diff_files:
                src = os.path.join(dcmp_local.left, name)
                dst = os.path.join(dcmp_local.right, name)
                report["planned"].append({"action": "replace", "src": src, "dst": dst, "rel": os.path.join(rel_prefix, name)})
            for subname, sub in dcmp_local.subdirs.items():
                _collect_planned(sub, os.path.join(rel_prefix, subname))

        _collect_planned(dcmp)

        if dry_run:
            return report

        # non-dry run: perform operations with backups if requested
        backup_dir = None
        if backup:
            from datetime import datetime
            ts = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
            backup_dir = os.path.join(target_dir, f'.aw_backup_{ts}')
            try:
                os.makedirs(backup_dir, exist_ok=True)
            except Exception as e:
                report["errors"].append(str(e))

        # Apply creates/updates
        # Apply in a deterministic order: first create/update, then deletes
        for item in [p for p in report["planned"] if p["action"] in ("create_or_update", "replace")]:
            try:
                src = item.get("src")
                dst = item.get("dst")
                success, msg = _safe_copy(src, dst, backup_dir)
                if success:
                    report["executed"].append({"ok": True, "msg": msg, "rel": item.get("rel")})
                else:
                    report["errors"].append(msg)
            except Exception as e:
                report["errors"].append(str(e))

        # Apply deletes
        for item in [p for p in report["planned"] if p["action"] == "delete"]:
            try:
                path = item.get("path")
                success, msg = _safe_remove(path, backup_dir)
                if success:
                    report["executed"].append({"ok": True, "msg": msg, "rel": item.get("rel")})
                else:
                    report["errors"].append(msg)
            except Exception as e:
                report["errors"].append(str(e))

        return report
