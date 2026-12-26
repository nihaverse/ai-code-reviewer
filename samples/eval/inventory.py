class Inventory:
    def __init__(self):
        self.items = {}

    def add(self, name: str, qty: int) -> None:
        self.items[name] = self.items.get(name, 0) + qty

    def remove(self, name: str, qty: int) -> None:
        current = self.items.get(name, 0)
        self.items[name] = current - qty

    def total(self) -> int:
        count = 0
        for qty in self.items.values():
            count += qty
        return count

    def report(self) -> str:
        lines = []
        for name, qty in self.items.items():
            unused = name.upper()
            lines.append(f"{name}: {qty}")
        return "\n".join(lines)
    