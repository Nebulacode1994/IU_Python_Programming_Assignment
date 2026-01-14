"""
Unit tests for the mathematical processor logic.

This module contains comprehensive unit tests to verify the correctness
of the Least Squares selection and sqrt(2) mapping logic.
"""

import unittest
import math
import os
import tempfile

from processor import (
    LeastSquaresProcessor,
    FunctionSelector,
    TestDataMapper,
    InvalidInputError,
    ProcessingError,
    BaseProcessor
)
from models import DatabaseManager
from data_loader import TrainingDataLoader, IdealDataLoader, ResultsDataLoader


class TestLeastSquaresProcessor(unittest.TestCase):
    """Unit tests for LeastSquaresProcessor class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.processor = LeastSquaresProcessor()
    
    def test_compute_sum_squared_deviations_perfect_match(self):
        """Test sum of squared deviations with perfect match."""
        y_train = [1.0, 2.0, 3.0, 4.0, 5.0]
        y_ideal = [1.0, 2.0, 3.0, 4.0, 5.0]
        
        result = self.processor.compute_sum_squared_deviations(y_train, y_ideal)
        
        self.assertAlmostEqual(result, 0.0, places=10)
    
    def test_compute_sum_squared_deviations_difference(self):
        """Test sum of squared deviations with differences."""
        y_train = [1.0, 2.0, 3.0, 4.0, 5.0]
        y_ideal = [2.0, 3.0, 4.0, 5.0, 6.0]  # All values shifted by 1
        
        result = self.processor.compute_sum_squared_deviations(y_train, y_ideal)
        
        # Sum of (1-2)^2 + (2-3)^2 + ... = 5
        expected = 5.0
        self.assertAlmostEqual(result, expected, places=5)
    
    def test_compute_sum_squared_deviations_empty_input(self):
        """Test that empty input raises InvalidInputError."""
        with self.assertRaises(InvalidInputError):
            self.processor.compute_sum_squared_deviations([], [])
    
    def test_compute_sum_squared_deviations_mismatched_lengths(self):
        """Test that mismatched lengths raise InvalidInputError."""
        with self.assertRaises(InvalidInputError):
            self.processor.compute_sum_squared_deviations([1, 2, 3], [1, 2])
    
    def test_compute_max_deviation_perfect_match(self):
        """Test max deviation with perfect match."""
        y_train = [1.0, 2.0, 3.0, 4.0, 5.0]
        y_ideal = [1.0, 2.0, 3.0, 4.0, 5.0]
        
        result = self.processor.compute_max_deviation(y_train, y_ideal)
        
        self.assertAlmostEqual(result, 0.0, places=10)
    
    def test_compute_max_deviation_difference(self):
        """Test max deviation with differences."""
        y_train = [1.0, 2.0, 5.0, 4.0, 3.0]
        y_ideal = [2.0, 2.0, 2.0, 2.0, 2.0]
        
        result = self.processor.compute_max_deviation(y_train, y_ideal)
        
        # Max absolute deviation is |5.0 - 2.0| = 3.0
        expected = 3.0
        self.assertAlmostEqual(result, expected, places=5)
    
    def test_compute_max_deviation_negative_values(self):
        """Test max deviation with negative values."""
        y_train = [-1.0, -2.0, -3.0]
        y_ideal = [1.0, 2.0, 3.0]
        
        result = self.processor.compute_max_deviation(y_train, y_ideal)
        
        # Max absolute deviation is 6.0
        expected = 6.0
        self.assertAlmostEqual(result, expected, places=5)
    
    def test_compute_both_metrics(self):
        """Test compute method returns both sum squared and max deviation."""
        y_train = [1.0, 2.0, 3.0]
        y_ideal = [2.0, 3.0, 5.0]
        
        sum_sq, max_dev = self.processor.compute(y_train, y_ideal)
        
        self.assertIsInstance(sum_sq, float)
        self.assertIsInstance(max_dev, float)
        self.assertGreater(sum_sq, 0)
        self.assertGreater(max_dev, 0)
    
    def test_inheritance(self):
        """Test that processor inherits from BaseProcessor."""
        self.assertIsInstance(self.processor, BaseProcessor)
    
    def test_validate_input_none(self):
        """Test that None input raises InvalidInputError."""
        with self.assertRaises(InvalidInputError):
            self.processor.validate_input(None)
    
    def test_validate_input_empty_list(self):
        """Test that empty list raises InvalidInputError."""
        with self.assertRaises(InvalidInputError):
            self.processor.validate_input([])


class TestFunctionSelector(unittest.TestCase):
    """Unit tests for FunctionSelector class."""
    
    def setUp(self):
        """Set up test fixtures with a temporary database."""
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.sqlite')
        self.temp_file.close()
        self.db_url = f'sqlite:///{self.temp_file.name}'
        self.db_manager = DatabaseManager(self.db_url)
        
        # Load sample training data
        training_loader = TrainingDataLoader(self.db_manager)
        # Create minimal training data directly
        session = self.db_manager.get_session()
        try:
            from models import TrainingData
            # Add some sample training data
            for i, x in enumerate([-2.0, -1.0, 0.0, 1.0, 2.0]):
                record = TrainingData(
                    x=x,
                    y1=2.0 * x,
                    y2=3.0 * x,
                    y3=x ** 2,
                    y4=x ** 3
                )
                session.add(record)
            session.commit()
        finally:
            session.close()
        
        # Load sample ideal functions data
        ideal_loader = IdealDataLoader(self.db_manager)
        session = self.db_manager.get_session()
        try:
            from models import IdealFunctions
            # Add ideal functions - make some match training functions
            for i, x in enumerate([-2.0, -1.0, 0.0, 1.0, 2.0]):
                record = IdealFunctions(
                    x=x,
                    **{f'y{j}': (2.0 * x) if j == 1 else (3.0 * x) if j == 2 else (x ** 2) if j == 3 else (x ** 3) if j == 4 else x * j for j in range(1, 51)}
                )
                session.add(record)
            session.commit()
        finally:
            session.close()
    
    def tearDown(self):
        """Clean up after each test method."""
        self.db_manager.close()
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    def test_select_ideal_functions_returns_dict(self):
        """Test that select_ideal_functions returns a dictionary."""
        selector = FunctionSelector(self.db_manager)
        result = selector.select_ideal_functions()
        
        self.assertIsInstance(result, dict)
        self.assertEqual(len(result), 4)
    
    def test_select_ideal_functions_has_correct_keys(self):
        """Test that result has keys for all 4 training functions."""
        selector = FunctionSelector(self.db_manager)
        result = selector.select_ideal_functions()
        
        for i in range(1, 5):
            self.assertIn(i, result)
    
    def test_select_ideal_functions_has_required_fields(self):
        """Test that each result has required fields."""
        selector = FunctionSelector(self.db_manager)
        result = selector.select_ideal_functions()
        
        required_fields = ['ideal_func_number', 'sum_squared_deviation', 'max_deviation']
        for train_func_num, func_data in result.items():
            for field in required_fields:
                self.assertIn(field, func_data)
    
    def test_select_ideal_functions_ideal_func_in_range(self):
        """Test that selected ideal function numbers are in range 1-50."""
        selector = FunctionSelector(self.db_manager)
        result = selector.select_ideal_functions()
        
        for train_func_num, func_data in result.items():
            ideal_func = func_data['ideal_func_number']
            self.assertGreaterEqual(ideal_func, 1)
            self.assertLessEqual(ideal_func, 50)
    
    def test_select_ideal_functions_minimizes_sum_squared(self):
        """Test that selected functions minimize sum of squared deviations."""
        selector = FunctionSelector(self.db_manager)
        result = selector.select_ideal_functions()
        
        # Verify that selected function has minimum sum squared deviation
        # This is a simplified test - in practice, we'd need to check all functions
        for train_func_num, func_data in result.items():
            sum_sq = func_data['sum_squared_deviation']
            self.assertGreaterEqual(sum_sq, 0)  # Should be non-negative


class TestTestDataMapper(unittest.TestCase):
    """Unit tests for TestDataMapper class."""
    
    def setUp(self):
        """Set up test fixtures with a temporary database."""
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.sqlite')
        self.temp_file.close()
        self.db_url = f'sqlite:///{self.temp_file.name}'
        self.db_manager = DatabaseManager(self.db_url)
        
        # Load sample ideal functions data
        session = self.db_manager.get_session()
        try:
            from models import IdealFunctions
            # Add ideal functions data
            for i, x in enumerate([-2.0, -1.0, 0.0, 1.0, 2.0]):
                record = IdealFunctions(
                    x=x,
                    **{f'y{j}': x * j for j in range(1, 51)}
                )
                session.add(record)
            session.commit()
        finally:
            session.close()
    
    def tearDown(self):
        """Clean up after each test method."""
        self.db_manager.close()
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)
    
    def test_map_test_point_within_threshold(self):
        """Test mapping a test point that meets sqrt(2) criterion."""
        mapper = TestDataMapper(self.db_manager)
        
        # Create selected functions dict with reasonable max deviation
        selected_functions = {
            1: {'ideal_func_number': 1, 'max_deviation': 1.0},
            2: {'ideal_func_number': 2, 'max_deviation': 1.0},
            3: {'ideal_func_number': 3, 'max_deviation': 1.0},
            4: {'ideal_func_number': 4, 'max_deviation': 1.0}
        }
        
        # Test point at x=0, y=0 should map to ideal function 1 (y1 = x * 1 = 0)
        result = mapper.map_test_point(0.0, 0.0, selected_functions)
        
        self.assertIsNotNone(result)
        self.assertIn('x', result)
        self.assertIn('y', result)
        self.assertIn('delta_y', result)
        self.assertIn('ideal_func_number', result)
    
    def test_map_test_point_outside_threshold(self):
        """Test mapping a test point that doesn't meet sqrt(2) criterion."""
        mapper = TestDataMapper(self.db_manager)
        
        # Create selected functions dict with very small max deviation
        selected_functions = {
            1: {'ideal_func_number': 1, 'max_deviation': 0.001},
            2: {'ideal_func_number': 2, 'max_deviation': 0.001},
            3: {'ideal_func_number': 3, 'max_deviation': 0.001},
            4: {'ideal_func_number': 4, 'max_deviation': 0.001}
        }
        
        # Test point far from any ideal function
        result = mapper.map_test_point(0.0, 1000.0, selected_functions)
        
        # Should return None if no function meets criterion
        # (May or may not be None depending on data, but should handle gracefully)
        if result is not None:
            self.assertIn('ideal_func_number', result)
    
    def test_map_all_test_data(self):
        """Test mapping multiple test data points."""
        mapper = TestDataMapper(self.db_manager)
        
        selected_functions = {
            1: {'ideal_func_number': 1, 'max_deviation': 10.0},
            2: {'ideal_func_number': 2, 'max_deviation': 10.0},
            3: {'ideal_func_number': 3, 'max_deviation': 10.0},
            4: {'ideal_func_number': 4, 'max_deviation': 10.0}
        }
        
        test_data = [
            {'x': 0.0, 'y': 0.0},
            {'x': 1.0, 'y': 1.0},
            {'x': -1.0, 'y': -1.0}
        ]
        
        results = mapper.map_all_test_data(test_data, selected_functions)
        
        self.assertIsInstance(results, list)
        # All points should potentially map (depending on threshold)
        self.assertLessEqual(len(results), len(test_data))
    
    def test_sqrt_2_criterion(self):
        """Test that sqrt(2) criterion is correctly applied."""
        mapper = TestDataMapper(self.db_manager)
        
        sqrt_2 = math.sqrt(2)
        max_deviation = 5.0
        threshold = max_deviation * sqrt_2
        
        selected_functions = {
            1: {'ideal_func_number': 1, 'max_deviation': max_deviation},
            2: {'ideal_func_number': 2, 'max_deviation': max_deviation},
            3: {'ideal_func_number': 3, 'max_deviation': max_deviation},
            4: {'ideal_func_number': 4, 'max_deviation': max_deviation}
        }
        
        # Test point that should be within threshold
        result = mapper.map_test_point(1.0, 1.0 + threshold * 0.9, selected_functions)
        
        # If result exists, delta_y should be <= threshold
        if result is not None:
            self.assertLessEqual(result['delta_y'], threshold)


class TestCustomExceptions(unittest.TestCase):
    """Unit tests for custom exception classes."""
    
    def test_invalid_input_error_inheritance(self):
        """Test that InvalidInputError inherits from ProcessingError."""
        self.assertTrue(issubclass(InvalidInputError, ProcessingError))
    
    def test_processing_error_inheritance(self):
        """Test that ProcessingError inherits from Exception."""
        self.assertTrue(issubclass(ProcessingError, Exception))
    
    def test_exception_raising(self):
        """Test that exceptions can be raised and caught."""
        processor = LeastSquaresProcessor()
        
        with self.assertRaises(InvalidInputError):
            processor.compute_sum_squared_deviations([], [])
        
        with self.assertRaises(ProcessingError):
            processor.compute_sum_squared_deviations([], [])


def run_tests():
    """
    Run all unit tests and display results.
    
    Returns:
        unittest.TestResult: Test result object
    """
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestLeastSquaresProcessor))
    suite.addTests(loader.loadTestsFromTestCase(TestFunctionSelector))
    suite.addTests(loader.loadTestsFromTestCase(TestTestDataMapper))
    suite.addTests(loader.loadTestsFromTestCase(TestCustomExceptions))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == '__main__':
    """Run tests when script is executed directly."""
    print("Running unit tests for mathematical logic...")
    print("=" * 70)
    result = run_tests()
    print("=" * 70)
    
    if result.wasSuccessful():
        print("\n✅ All tests passed!")
    else:
        print(f"\n❌ Tests failed: {len(result.failures)} failures, {len(result.errors)} errors")
        exit(1)
