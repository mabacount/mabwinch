import sys, traceback
modules = ['sys', 'PySide6', 'qfluentwidgets', 'config', 'data_model', 'file_operations', 'managers', 'ui_components', 'main']
for m in modules:
    try:
        __import__(m)
        print('OK', m)
    except Exception as e:
        print('ERR', m)
        traceback.print_exc()
        break
else:
    print('ALL_OK')
