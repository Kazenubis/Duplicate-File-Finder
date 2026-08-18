import os
import tempfile
import unittest

from dedupe import find_duplicates, reclaimable_space, plan_deletions, delete_files, human_size


def write(path, content):
    with open(path, "wb") as f:
        f.write(content)


class TestFindDuplicates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        write(os.path.join(self.root, "a.txt"), b"same content")
        write(os.path.join(self.root, "b.txt"), b"same content")   # dup of a.txt
        write(os.path.join(self.root, "c.txt"), b"different!")     # unique
        os.makedirs(os.path.join(self.root, "sub"))
        write(os.path.join(self.root, "sub", "d.txt"), b"same content")  # dup, nested

    def tearDown(self):
        self.tmp.cleanup()

    def test_finds_duplicate_group_across_subfolders(self):
        dups = find_duplicates(self.root)
        self.assertEqual(len(dups), 1)
        group = list(dups.values())[0]
        self.assertEqual(len(group), 3)  # a.txt, b.txt, sub/d.txt

    def test_unique_file_not_included(self):
        dups = find_duplicates(self.root)
        all_paths = [p for group in dups.values() for p in group]
        self.assertFalse(any(p.endswith("c.txt") for p in all_paths))

    def test_no_duplicates_in_clean_folder(self):
        with tempfile.TemporaryDirectory() as clean:
            write(os.path.join(clean, "only.txt"), b"nothing else like me")
            self.assertEqual(find_duplicates(clean), {})


class TestReclaimableSpace(unittest.TestCase):
    def test_counts_all_but_one_copy_per_group(self):
        dups = {"hash1": ["/a", "/b", "/c"]}
        # can't stat real files here, so test via a controlled fixture instead
        with tempfile.TemporaryDirectory() as root:
            paths = [os.path.join(root, n) for n in ("a", "b", "c")]
            for p in paths:
                write(p, b"12345")  # 5 bytes each
            dups = {"hash1": paths}
            self.assertEqual(reclaimable_space(dups), 5 * 2)  # keep 1, reclaim 2 copies


class TestPlanAndDelete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.paths = [os.path.join(self.tmp.name, n) for n in ("z.txt", "a.txt", "m.txt")]
        for p in self.paths:
            write(p, b"dup")

    def tearDown(self):
        self.tmp.cleanup()

    def test_plan_keeps_alphabetically_first(self):
        dups = {"hash1": self.paths}
        to_delete = plan_deletions(dups)
        kept = set(self.paths) - set(to_delete)
        self.assertEqual(kept, {os.path.join(self.tmp.name, "a.txt")})
        self.assertEqual(len(to_delete), 2)

    def test_delete_files_removes_only_planned_files(self):
        dups = {"hash1": self.paths}
        to_delete = plan_deletions(dups)
        deleted = delete_files(to_delete)
        self.assertEqual(set(deleted), set(to_delete))
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "a.txt")))
        for p in to_delete:
            self.assertFalse(os.path.exists(p))


class TestHumanSize(unittest.TestCase):
    def test_bytes(self):
        self.assertEqual(human_size(500), "500 B")

    def test_megabytes(self):
        self.assertEqual(human_size(5 * 1024 * 1024), "5.0 MB")


if __name__ == "__main__":
    unittest.main()
