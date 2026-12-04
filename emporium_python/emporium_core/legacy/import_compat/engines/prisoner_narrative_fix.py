with open('emporium_core/engines/prisoner_narrative.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix PrisonerFamilyMember - add in_camp property
old = """@dataclass(frozen=True, slots=True)
class PrisonerFamilyMember:
    kind: str
    name: str
    relation: str
    detail: str
    female: bool | None = None
    inCamp: bool | None = None  # noqa: N815"""

new = """@dataclass(frozen=True, slots=True)
class PrisonerFamilyMember:
    kind: str
    name: str
    relation: str
    detail: str
    female: bool | None = None
    inCamp: bool | None = None  # noqa: N815

    @property
    def in_camp(self) -> bool | None:
        return self.inCamp"""

if old in content:
    content = content.replace(old, new)
    print('Replaced PrisonerFamilyMember')
else:
    print('PrisonerFamilyMember not found')

with open('emporium_core/engines/prisoner_narrative.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')