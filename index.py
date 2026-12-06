# In-memory index: a sorted list of [key, value] pairs used instead of a dict.


class Index:
    def __init__(self):
        # list of [key, value] pairs sorted by key
        self.entries = []

    # binary search, returns (position, found)
    def _find(self, key):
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

    # returns the value or None
    def get(self, key):
        pos, found = self._find(key)
        if found:
            return self.entries[pos][1]
        return None

    # adds the key or replaces its value
    def set(self, key, value):
        pos, found = self._find(key)
        if found:
            self.entries[pos][1] = value
        else:
            self.entries.insert(pos, [key, value])

    # returns True if the key was removed
    def delete(self, key):
        pos, found = self._find(key)
        if found:
            self.entries.pop(pos)
            return True
        return False

    def contains(self, key):
        pos, found = self._find(key)
        return found

    def keys(self):
        return [entry[0] for entry in self.entries]

    def items(self):
        return [(entry[0], entry[1]) for entry in self.entries]

    # keys between start and end, an empty string means no limit
    def keys_in_range(self, start, end):
        result = []
        for key, _value in self.entries:
            if start != "" and key < start:
                continue
            if end != "" and key > end:
                break
            result.append(key)
        return result

    def clear(self):
        self.entries = []

    def __len__(self):
        return len(self.entries)
