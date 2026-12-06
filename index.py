"""In-memory index for the key-value store.

The assignment says we can't use Python's built-in dict, so this class
stores entries in a plain list of [key, value] pairs. The list is always
kept sorted by key, which lets us:
  - find a key quickly with binary search
  - answer RANGE queries by walking the list in order
"""


class Index:
    def __init__(self):
        # list of [key, value] pairs, sorted by key
        self.entries = []

    def _find(self, key):
        """Binary search for key.

        Returns (position, found). If the key is not in the list, position
        is where it would need to be inserted to keep the list sorted.
        """
        low = 0
        high = len(self.entries) - 1
        while low <= high:
            mid = (low + high) // 2
            mid_key = self.entries[mid][0]
            if mid_key == key:
                return mid, True
            elif mid_key < key:
                low = mid + 1
            else:
                high = mid - 1
        return low, False

    def get(self, key):
        """Return the value for key, or None if it doesn't exist."""
        pos, found = self._find(key)
        if found:
            return self.entries[pos][1]
        return None

    def set(self, key, value):
        """Add a key or replace its value (last write wins)."""
        pos, found = self._find(key)
        if found:
            self.entries[pos][1] = value
        else:
            self.entries.insert(pos, [key, value])

    def delete(self, key):
        """Remove a key. Returns True if it was there, False if not."""
        pos, found = self._find(key)
        if found:
            self.entries.pop(pos)
            return True
        return False

    def contains(self, key):
        pos, found = self._find(key)
        return found

    def keys(self):
        """All keys in sorted order."""
        return [entry[0] for entry in self.entries]

    def items(self):
        """All (key, value) pairs in sorted order."""
        return [(entry[0], entry[1]) for entry in self.entries]

    def keys_in_range(self, start, end):
        """Keys where start <= key <= end.

        An empty string for start or end means "no limit" on that side.
        """
        result = []
        for key, _value in self.entries:
            if start != "" and key < start:
                continue
            if end != "" and key > end:
                break  # list is sorted, so nothing after this can match
            result.append(key)
        return result

    def clear(self):
        self.entries = []

    def __len__(self):
        return len(self.entries)
