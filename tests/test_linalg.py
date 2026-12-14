import unittest

from circlelab.linalg import null_vector_3x3, real_eigenvalues_3x3, solve_linear_system


class SolveLinearSystemTests(unittest.TestCase):
    @staticmethod
    def multiply(matrix, x):
        return [sum(a * b for a, b in zip(row, x)) for row in matrix]

    def assert_solves(self, matrix, expected):
        got = solve_linear_system(matrix, self.multiply(matrix, expected))
        for g, e in zip(got, expected):
            self.assertAlmostEqual(g, e)

    def test_solves_simple_system(self):
        self.assert_solves([[2, 1, 0], [1, 3, 1], [0, 1, 4]], [0.5, 2.0, 3.0])

    def test_requires_row_swap_for_zero_leading_pivot(self):
        self.assert_solves([[0, 2, 1], [1, 1, 1], [2, 1, 0]], [1.0, -2.0, 4.0])

    def test_small_leading_pivot_stays_accurate(self):
        self.assert_solves([[1e-10, 1, 1], [1, 1, 0], [1, 0, 1]], [3.0, -1.0, 2.0])

    def test_singular_matrix_returns_none(self):
        self.assertIsNone(solve_linear_system([[1, 2, 3], [2, 4, 6], [1, 0, 1]], [1, 2, 3]))

    def test_zero_matrix_returns_none(self):
        self.assertIsNone(solve_linear_system([[0, 0], [0, 0]], [0, 0]))

    def test_inputs_are_not_modified(self):
        matrix = [[2.0, 1.0], [1.0, 3.0]]
        rhs = [3.0, 5.0]
        solve_linear_system(matrix, rhs)
        self.assertEqual(matrix, [[2.0, 1.0], [1.0, 3.0]])
        self.assertEqual(rhs, [3.0, 5.0])


class EigenHelperTests(unittest.TestCase):
    def test_diagonal_matrix_eigenvalues(self):
        values = real_eigenvalues_3x3([[1, 0, 0], [0, 2, 0], [0, 0, 3]])
        for got, want in zip(values, (1.0, 2.0, 3.0)):
            self.assertAlmostEqual(got, want)

    def test_symmetric_matrix_eigenvalues(self):
        values = real_eigenvalues_3x3([[2, 1, 0], [1, 3, 1], [0, 1, 4]])
        import math
        for got, want in zip(values, (3 - math.sqrt(3), 3.0, 3 + math.sqrt(3))):
            self.assertAlmostEqual(got, want)

    def test_matrix_with_complex_pair_still_finds_the_real_eigenvalue(self):
        values = real_eigenvalues_3x3([[0, -1, 0], [1, 0, 0], [0, 0, 2]])
        self.assertAlmostEqual(values[-1], 2.0)

    def test_null_vector_satisfies_eigen_equation(self):
        matrix = [[2, 1, 0], [1, 3, 1], [0, 1, 4]]
        for eigenvalue in real_eigenvalues_3x3(matrix):
            v = null_vector_3x3(matrix, eigenvalue)
            self.assertIsNotNone(v)
            for row, component in zip(matrix, v):
                self.assertAlmostEqual(sum(a * b for a, b in zip(row, v)),
                                       eigenvalue * component, places=9)

    def test_repeated_eigenvalue_has_no_unique_null_vector(self):
        matrix = [[2, 0, 0], [0, 2, 0], [0, 0, 5]]
        self.assertIsNone(null_vector_3x3(matrix, 2.0))


if __name__ == "__main__":
    unittest.main()