// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Diagnostics;

namespace RatTrainer {
    // Solve on a copy. Only the 81 locked clues are authoritative.
    public static class Sudoku {
        public static int[] Solve(int[] clues) {
            if (clues == null || clues.Length != 81) return null;
            int[] cells = (int[])clues.Clone();
            int[] used = new int[27];
            int count = 0;
            for (int i = 0; i < 81; i++) {
                int n = cells[i];
                if (n == 0) continue;
                if (n < 1 || n > 9) return null;
                int mask = 1 << n;
                if ((Available(used, i) & mask) == 0) return null;
                Toggle(used, i, mask);
                count++;
            }
            if (count == 0) return null;
            var clock = Stopwatch.StartNew();
            return Search(cells, used, clock) ? cells : null;
        }
        static int Box(int i) { return 18 + (i / 27) * 3 + i % 9 / 3; }
        static int Available(int[] used, int i) {
            return 0x3fe & ~(used[i/9] | used[9+i%9] | used[Box(i)]);
        }
        static void Toggle(int[] used, int i, int mask) {
            used[i/9] ^= mask;
            used[9+i%9] ^= mask;
            used[Box(i)] ^= mask;
        }
        static bool Search(int[] cells, int[] used, Stopwatch clock) {
            // Bound work on the Unity main thread even for a malformed puzzle.
            if (clock.ElapsedMilliseconds >= 80) return false;
            int best = -1, options = 0, min = 10;
            for (int i = 0; i < 81; i++) {
                if (cells[i] != 0) continue;
                int mask = Available(used, i);
                if (mask == 0) return false;
                int count = 0;
                for (int v = mask; v != 0; v &= v-1) count++;
                if (count < min) {
                    best = i; options = mask; min = count;
                    if (min == 1) break;
                }
            }
            if (best == -1) return true;
            for (int n = 1; n <= 9; n++) {
                int bit = 1 << n;
                if ((options & bit) == 0) continue;
                cells[best] = n;
                Toggle(used, best, bit);
                if (Search(cells, used, clock)) return true;
                Toggle(used, best, bit);
                cells[best] = 0;
            }
            return false;
        }
    }
}
