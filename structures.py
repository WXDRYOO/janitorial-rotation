"""structures.py - the four ADTs of CleanRota, written from scratch.

Linear:      CircularList (the janitor ring), Queue (carry-over), Stack (undo)
Non-linear:  GeneralTree (campus -> departments -> buildings)
"""


class Node:
    """One link of a linked structure: the item held and the next node."""
    __slots__ = ("data", "next")

    def __init__(self, data, nxt=None):
        self.data = data
        self.next = nxt


# ---------------------------------------------------------------- ring
class CircularList:
    """Circular singly linked list. `tail.next` is the head.
    One pointer marks the janitor who starts the week.
    Items must have a `.name` attribute."""

    def __init__(self):
        self.tail = None
        self.pointer = None
        self._size = 0

    def size(self):
        return self._size

    def _head(self):
        return self.tail.next if self.tail else None

    def add(self, item):
        """Add at the tail. O(1)."""
        node = Node(item)
        if self.tail is None:
            node.next = node
            self.tail = node
            self.pointer = node
        else:
            node.next = self.tail.next
            self.tail.next = node
            self.tail = node
        self._size += 1

    def find(self, name):
        """Return the item with this name (ignoring case) or None. O(n)."""
        cur = self._head()
        for _ in range(self._size):
            if cur.data.name.lower() == name.strip().lower():
                return cur.data
            cur = cur.next
        return None

    def remove(self, name):
        """Unlink the item. If the pointer sat on it, the pointer moves on. O(n)."""
        if self.tail is None:
            return False
        prev = self.tail
        cur = prev.next
        for _ in range(self._size):
            if cur.data.name.lower() == name.strip().lower():
                if self._size == 1:
                    self.tail = None
                    self.pointer = None
                else:
                    prev.next = cur.next
                    if cur is self.tail:
                        self.tail = prev
                    if cur is self.pointer:
                        self.pointer = cur.next
                self._size -= 1
                return True
            prev, cur = cur, cur.next
        return False

    def advance(self):
        """Return the item at the pointer and move the pointer forward. O(1)."""
        if self.pointer is None:
            return None
        item = self.pointer.data
        self.pointer = self.pointer.next
        return item

    def pointer_name(self):
        return self.pointer.data.name if self.pointer else None

    def set_pointer(self, name):
        cur = self._head()
        for _ in range(self._size):
            if cur.data.name.lower() == name.lower():
                self.pointer = cur
                return True
            cur = cur.next
        return False

    def to_list(self):
        """Items from the head to the tail."""
        out, cur = [], self._head()
        for _ in range(self._size):
            out.append(cur.data)
            cur = cur.next
        return out

    def to_list_from_pointer(self):
        """Items starting at the pointer, going once around. Pointer is not moved."""
        out, cur = [], self.pointer
        for _ in range(self._size):
            out.append(cur.data)
            cur = cur.next
        return out


# --------------------------------------------------------------- queue
class Queue:
    """Linked first-in, first-out queue (front -> rear)."""

    def __init__(self):
        self.head = None
        self.tail = None
        self._size = 0

    def size(self):
        return self._size

    def is_empty(self):
        return self.head is None

    def enqueue(self, item):
        node = Node(item)
        if self.tail is None:
            self.head = self.tail = node
        else:
            self.tail.next = node
            self.tail = node
        self._size += 1

    def dequeue(self):
        if self.head is None:
            return None
        node = self.head
        self.head = node.next
        if self.head is None:
            self.tail = None
        self._size -= 1
        return node.data

    def find(self, test):
        cur = self.head
        while cur:
            if test(cur.data):
                return cur.data
            cur = cur.next
        return None

    def remove_first_where(self, test):
        """Remove the first matching entry; the others keep their order."""
        prev, cur = None, self.head
        while cur:
            if test(cur.data):
                if prev is None:
                    self.head = cur.next
                else:
                    prev.next = cur.next
                if cur is self.tail:
                    self.tail = prev
                self._size -= 1
                return cur.data
            prev, cur = cur, cur.next
        return None

    def remove_where(self, test):
        """Remove every matching entry; returns how many were removed."""
        count = 0
        while self.remove_first_where(test) is not None:
            count += 1
        return count

    def to_list(self):
        out, cur = [], self.head
        while cur:
            out.append(cur.data)
            cur = cur.next
        return out


# --------------------------------------------------------------- stack
class Stack:
    """Linked last-in, first-out stack (top -> older items)."""

    def __init__(self):
        self.top = None
        self._size = 0

    def size(self):
        return self._size

    def is_empty(self):
        return self.top is None

    def push(self, item):
        self.top = Node(item, self.top)
        self._size += 1

    def pop(self):
        if self.top is None:
            return None
        node = self.top
        self.top = node.next
        self._size -= 1
        return node.data

    def to_list(self):
        """Top first."""
        out, cur = [], self.top
        while cur:
            out.append(cur.data)
            cur = cur.next
        return out


# ---------------------------------------------------------------- tree
class TreeNode:
    def __init__(self, name, kind):
        self.name = name
        self.kind = kind          # "campus", "department" or "building"
        self.children = []        # in insertion order


class GeneralTree:
    """General (n-ary) tree: campus root -> departments -> buildings."""

    def __init__(self, root_name):
        self.root = TreeNode(root_name, "campus")

    def find(self, name, node=None):
        """Depth-first search by name."""
        node = node or self.root
        if node.name == name:
            return node
        for child in node.children:
            hit = self.find(name, child)
            if hit:
                return hit
        return None

    def find_parent(self, name, node=None):
        node = node or self.root
        for child in node.children:
            if child.name == name:
                return node
            hit = self.find_parent(name, child)
            if hit:
                return hit
        return None

    def add_child(self, parent, name, kind):
        child = TreeNode(name, kind)
        parent.children.append(child)
        return child

    def preorder_buildings(self, node=None):
        """Building names in preorder (visit node, then each child in order)."""
        node = node or self.root
        out = [node.name] if node.kind == "building" else []
        for child in node.children:
            out.extend(self.preorder_buildings(child))
        return out

    def remove_subtree(self, name):
        """Detach a node (and everything below it). Returns the building
        names that were inside, or None if it cannot be removed."""
        node = self.find(name)
        if node is None or node is self.root:
            return None
        parent = self.find_parent(name)
        names = self.preorder_buildings(node)
        parent.children.remove(node)
        return names

    def path_to(self, name):
        def walk(node, trail):
            trail = trail + [node.name]
            if node.name == name:
                return trail
            for c in node.children:
                hit = walk(c, trail)
                if hit:
                    return hit
            return None
        return walk(self.root, []) or []

    def size(self, node=None):
        node = node or self.root
        return 1 + sum(self.size(c) for c in node.children)

    def departments(self):
        return [c for c in self.root.children if c.kind == "department"]

    # --- save / load
    def to_dict(self, node=None):
        node = node or self.root
        return {"name": node.name, "kind": node.kind,
                "children": [self.to_dict(c) for c in node.children]}

    @classmethod
    def from_dict(cls, data):
        tree = cls(data["name"])

        def fill(node, d):
            for cd in d["children"]:
                fill(tree.add_child(node, cd["name"], cd["kind"]), cd)
        fill(tree.root, data)
        return tree