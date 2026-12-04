with open('emporium_core/rng.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add default_random function
old = """    @property
    def draw_count(self) -> int:
        return self._seeded.draw_count"""

new = """    @property
    def draw_count(self) -> int:
        return self._seeded.draw_count


def default_random() -> float:
    \"\"\"Default random function using Python's random.random().\"\"\"
    import random
    return random.random()"""

if old in content:
    content = content.replace(old, new)
    print('Added default_random')
else:
    print('Not found')

with open('emporium_core/rng.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')