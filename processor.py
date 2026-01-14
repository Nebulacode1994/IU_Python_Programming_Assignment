"""
Mathematical processor module for assignment logic.

This module implements:
1. Least Squares selection of 4 ideal functions
2. sqrt(2) criterion mapping for test data
3. Inheritance-based processor architecture
4. Custom exception handling
"""

import math
from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional
from sqlalchemy.orm import Session

from models import DatabaseManager, TrainingData, IdealFunctions
from data_loader import TrainingDataLoader, IdealDataLoader


class ProcessingError(Exception):
    """Base exception class for processing errors."""
    pass


class InvalidInputError(ProcessingError):
    """Exception raised when input data is invalid."""
    pass


class ConvergenceError(ProcessingError):
    """Exception raised when an algorithm fails to converge."""
    pass


class BaseProcessor(ABC):
    """
    Abstract base class for mathematical processors.
    
    This class defines the interface that all processors must implement.
    Subclasses should implement the compute method for specific algorithms.
    """
    
    def __init__(self, name: str):
        """
        Initialize the base processor.
        
        Args:
            name: Name identifier for this processor type
        """
        self.name = name
    
    @abstractmethod
    def compute(self, *args, **kwargs):
        """
        Abstract method to perform computation.
        
        Subclasses must implement this method with their specific algorithm.
        
        Args:
            *args: Variable positional arguments
            **kwargs: Variable keyword arguments
            
        Returns:
            Any: The computed result (type varies by subclass)
        """
        pass
    
    def validate_input(self, data):
        """
        Validate input data.
        
        Args:
            data: Input data to validate
            
        Raises:
            InvalidInputError: If input data is invalid
        """
        if data is None:
            raise InvalidInputError("Input data cannot be None")
        if isinstance(data, (list, tuple)) and len(data) == 0:
            raise InvalidInputError("Input data cannot be empty")


class LeastSquaresProcessor(BaseProcessor):
    """
    Processor for Least Squares regression calculations.
    
    This class implements the Least Squares method for calculating
    the sum of squared deviations between two datasets.
    """
    
    def __init__(self):
        """Initialize the Least Squares processor."""
        super().__init__("Least Squares")
    
    def compute_sum_squared_deviations(self, y_train: List[float], y_ideal: List[float]) -> float:
        """
        Compute sum of squared deviations between training and ideal data.
        
        This implements the Least Squares criterion for function selection.
        Formula: Σ(y_train - y_ideal)²
        
        Args:
            y_train: List of y-values from training data
            y_ideal: List of y-values from ideal function
            
        Returns:
            float: Sum of squared deviations
            
        Raises:
            InvalidInputError: If input data is invalid
        """
        self.validate_input(y_train)
        self.validate_input(y_ideal)
        
        if len(y_train) != len(y_ideal):
            raise InvalidInputError(
                f"Length mismatch: y_train has {len(y_train)} elements, "
                f"y_ideal has {len(y_ideal)} elements"
            )
        
        if len(y_train) == 0:
            raise InvalidInputError("Input data cannot be empty")
        
        # Calculate sum of squared deviations
        sum_squared = sum((y_t - y_i) ** 2 for y_t, y_i in zip(y_train, y_ideal))
        return sum_squared
    
    def compute_max_deviation(self, y_train: List[float], y_ideal: List[float]) -> float:
        """
        Compute maximum absolute deviation between training and ideal data.
        
        This is used for the sqrt(2) criterion in test data mapping.
        Formula: max(|y_train - y_ideal|)
        
        Args:
            y_train: List of y-values from training data
            y_ideal: List of y-values from ideal function
            
        Returns:
            float: Maximum absolute deviation
            
        Raises:
            InvalidInputError: If input data is invalid
        """
        self.validate_input(y_train)
        self.validate_input(y_ideal)
        
        if len(y_train) != len(y_ideal):
            raise InvalidInputError(
                f"Length mismatch: y_train has {len(y_train)} elements, "
                f"y_ideal has {len(y_ideal)} elements"
            )
        
        if len(y_train) == 0:
            raise InvalidInputError("Input data cannot be empty")
        
        # Calculate maximum absolute deviation
        max_dev = max(abs(y_t - y_i) for y_t, y_i in zip(y_train, y_ideal))
        return max_dev
    
    def compute(self, y_train: List[float], y_ideal: List[float]) -> Tuple[float, float]:
        """
        Compute both sum of squared deviations and max deviation.
        
        Args:
            y_train: List of y-values from training data
            y_ideal: List of y-values from ideal function
            
        Returns:
            tuple: (sum_squared_deviations, max_deviation)
        """
        sum_sq = self.compute_sum_squared_deviations(y_train, y_ideal)
        max_dev = self.compute_max_deviation(y_train, y_ideal)
        return sum_sq, max_dev


class FunctionSelector:
    """
    Selects the 4 best ideal functions using Least Squares criterion.
    
    For each of the 4 training functions, this class finds the ideal function
    that minimizes the sum of squared deviations.
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize the function selector.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db_manager = db_manager
        self.ls_processor = LeastSquaresProcessor()
        self.training_loader = TrainingDataLoader(db_manager)
        self.ideal_loader = IdealDataLoader(db_manager)
    
    def select_ideal_functions(self) -> Dict[int, Dict[str, any]]:
        """
        Select the 4 ideal functions that best fit the training data.
        
        For each training function (1-4), finds the ideal function (1-50)
        that minimizes the sum of squared deviations.
        
        Returns:
            Dict mapping training function number (1-4) to:
                - ideal_func_number: selected ideal function number
                - sum_squared_deviation: sum of squared deviations
                - max_deviation: maximum deviation between training and ideal
        
        Raises:
            ProcessingError: If selection fails
        """
        try:
            # Get all training data
            training_data = self.training_loader.get_all_data()
            if not training_data:
                raise ProcessingError("No training data found in database")
            
            # Get all ideal functions data
            ideal_data = self.ideal_loader.get_all_data()
            if not ideal_data:
                raise ProcessingError("No ideal functions data found in database")
            
            # Extract y-values for training functions
            training_y_values = {
                1: [record.y1 for record in training_data],
                2: [record.y2 for record in training_data],
                3: [record.y3 for record in training_data],
                4: [record.y4 for record in training_data]
            }
            
            # Ensure x-values match
            training_x = [record.x for record in training_data]
            ideal_x = [record.x for record in ideal_data]
            
            if training_x != ideal_x:
                # Need to interpolate or match x-values
                # For simplicity, assume they match or handle interpolation
                raise ProcessingError(
                    "Training and ideal data x-values do not match. "
                    "Interpolation not implemented."
                )
            
            selected_functions = {}
            
            # For each training function (1-4)
            for train_func_num in range(1, 5):
                y_train = training_y_values[train_func_num]
                best_ideal_func = None
                best_sum_sq = float('inf')
                best_max_dev = float('inf')
                
                # Try each ideal function (1-50)
                for ideal_func_num in range(1, 51):
                    # Get y-values for this ideal function
                    y_ideal = [record.get_y_value(ideal_func_num) for record in ideal_data]
                    
                    # Calculate sum of squared deviations
                    sum_sq, max_dev = self.ls_processor.compute(y_train, y_ideal)
                    
                    # Update best if this is better
                    if sum_sq < best_sum_sq:
                        best_sum_sq = sum_sq
                        best_max_dev = max_dev
                        best_ideal_func = ideal_func_num
                
                if best_ideal_func is None:
                    raise ProcessingError(f"Failed to find ideal function for training function {train_func_num}")
                
                selected_functions[train_func_num] = {
                    'ideal_func_number': best_ideal_func,
                    'sum_squared_deviation': best_sum_sq,
                    'max_deviation': best_max_dev
                }
            
            return selected_functions
            
        except Exception as e:
            if isinstance(e, ProcessingError):
                raise
            raise ProcessingError(f"Error selecting ideal functions: {str(e)}")


class TestDataMapper:
    """
    Maps test data points to ideal functions using sqrt(2) criterion.
    
    A test point is mapped to an ideal function if the deviation does not
    exceed the maximum deviation (from training to ideal) multiplied by sqrt(2).
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize the test data mapper.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db_manager = db_manager
        self.ls_processor = LeastSquaresProcessor()
        self.ideal_loader = IdealDataLoader(db_manager)
        self.sqrt_2 = math.sqrt(2)
    
    def _interpolate_y_value(self, x: float, ideal_func_num: int) -> Optional[float]:
        """
        Interpolate y-value for a given x from ideal function data.
        
        Uses linear interpolation if x is between two points,
        or returns None if x is outside the range.
        
        Args:
            x: X-value to interpolate
            ideal_func_num: Ideal function number (1-50)
            
        Returns:
            float: Interpolated y-value, or None if out of range
        """
        # Get all data points for this ideal function
        function_data = self.ideal_loader.get_function_data(ideal_func_num)
        
        if not function_data:
            return None
        
        # Find the two points to interpolate between
        for i in range(len(function_data) - 1):
            x1, y1 = function_data[i]
            x2, y2 = function_data[i + 1]
            
            # Check if x is in this range
            if x1 <= x <= x2 or x2 <= x <= x1:
                # Linear interpolation
                if x2 == x1:
                    return y1
                y = y1 + (x - x1) * (y2 - y1) / (x2 - x1)
                return y
        
        # Check if x is exactly equal to any point
        for x_val, y_val in function_data:
            if abs(x - x_val) < 1e-10:
                return y_val
        
        return None
    
    def map_test_point(
        self,
        x: float,
        y: float,
        selected_functions: Dict[int, Dict[str, any]]
    ) -> Optional[Dict[str, any]]:
        """
        Map a single test point to an ideal function using sqrt(2) criterion.
        
        Criterion: The deviation from test point to ideal function must not
        exceed the max deviation (from training to ideal) multiplied by sqrt(2).
        
        Args:
            x: X-value of test point
            y: Y-value of test point
            selected_functions: Dictionary from select_ideal_functions()
        
        Returns:
            Dict with keys: x, y, delta_y, ideal_func_number
            or None if no mapping is possible
        """
        best_match = None
        best_deviation = float('inf')
        
        # Try each of the 4 selected ideal functions
        for train_func_num in range(1, 5):
            ideal_func_num = selected_functions[train_func_num]['ideal_func_number']
            max_deviation = selected_functions[train_func_num]['max_deviation']
            
            # Get y-value from ideal function (interpolate if necessary)
            ideal_y = self._interpolate_y_value(x, ideal_func_num)
            if ideal_y is None:
                continue  # x is outside range of this ideal function
            
            # Calculate deviation
            deviation = abs(y - ideal_y)
            
            # Check sqrt(2) criterion
            threshold = max_deviation * self.sqrt_2
            
            if deviation <= threshold:
                # This function meets the criterion
                if deviation < best_deviation:
                    best_deviation = deviation
                    best_match = {
                        'x': x,
                        'y': y,
                        'delta_y': deviation,
                        'ideal_func_number': ideal_func_num
                    }
        
        return best_match
    
    def map_all_test_data(
        self,
        test_data: List[Dict[str, float]],
        selected_functions: Dict[int, Dict[str, any]]
    ) -> List[Dict[str, any]]:
        """
        Map all test data points to ideal functions.
        
        Args:
            test_data: List of dicts with 'x' and 'y' keys
            selected_functions: Dictionary from select_ideal_functions()
        
        Returns:
            List of mapped results (dicts with x, y, delta_y, ideal_func_number)
            Only includes points that meet the sqrt(2) criterion
        """
        mapped_results = []
        
        for test_point in test_data:
            result = self.map_test_point(
                test_point['x'],
                test_point['y'],
                selected_functions
            )
            
            if result is not None:
                mapped_results.append(result)
        
        return mapped_results
