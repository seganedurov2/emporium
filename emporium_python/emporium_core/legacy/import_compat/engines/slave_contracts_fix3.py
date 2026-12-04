with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix DeliverResult - add setter for delivered_ids property
old = """    @property
    def delivered_ids(self) -> list[str]:
        return self.deliveredIds"""

new = """    @property
    def delivered_ids(self) -> list[str]:
        return self.deliveredIds

    @delivered_ids.setter
    def delivered_ids(self, value: list[str]) -> None:
        self.deliveredIds = value"""

if old in content:
    content = content.replace(old, new)
    print('Fixed DeliverResult setter')
else:
    print('DeliverResult setter not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')