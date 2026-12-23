// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Diagnostics;
using RatTrainer;

class SolverTests {
    static int[] Puzzle(string s) {
        return Array.ConvertAll(s.ToCharArray(), c => c - '0');
    }
    static void Check(bool ok) {
        if (!ok) throw new Exception("Sudoku check failed");
    }
    static void Main() {
        var sample = Puzzle("530070000600195000098000060800060003400803001700020006060000280000419005000080079");
        var hard = Puzzle("800000000003600000070090200050007000000045700000100030001000068008500010090000400");
        var clock = new Stopwatch();
        double worst = 0;
        for (int pass = 0; pass < 100; pass++) {
            var input = pass%2 == 0 ? sample : hard;
            var before = (int[])input.Clone();
            clock.Restart();
            var result = Sudoku.Solve(input);
            clock.Stop();
            worst = Math.Max(worst,clock.Elapsed.TotalMilliseconds);
            Check(result != null && result.Length==81);
            for(int i=0; i<9; i++) {
                int row=0, col=0, square=0;
                for(int j=0; j<9; j++) {
                    int k = i*9+j;
                    Check(input[k]==before[k] && (input[k]==0 || result[k]==input[k]));
                    row |= 1 << result[k];
                    col |= 1 << result[j*9+i];
                    square |= 1 << result[27*(i/3)+3*(i%3)+9*(j/3)+j%3];
                }
                Check(row==1022 && col==1022 && square==1022);
            }
        }
        Check(Sudoku.Solve(null)==null && Sudoku.Solve(new int[81])==null && Sudoku.Solve(new int[80])==null);
        sample[2]=3;
        Check(Sudoku.Solve(sample)==null);
        sample[2]=10;
        Check(Sudoku.Solve(sample)==null);
        Console.WriteLine("100 normal/hard boards passed. Worst solve {0:F3} ms. Invalid boards rejected.",worst);
    }
}
