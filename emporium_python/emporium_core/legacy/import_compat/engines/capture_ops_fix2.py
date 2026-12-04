with open('emporium_core/engines/capture_ops.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix import - add field
old = "from dataclasses import dataclass, replace"
new = "from dataclasses import dataclass, field, replace"

if old in content:
    content = content.replace(old, new)
    print('Fixed import')
else:
    print('Import not found')

with open('emporium_core/engines/capture_ops.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')