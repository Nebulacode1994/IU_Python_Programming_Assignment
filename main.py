"""
Main application module.

This module implements the complete assignment workflow:
1. Load training data into database
2. Load ideal functions into database
3. Select 4 ideal functions using Least Squares
4. Load test data
5. Map test data using sqrt(2) criterion
6. Save results to database
7. Visualize everything
"""

import os
import sys

from models import DatabaseManager
from data_loader import (
    TrainingDataLoader,
    IdealDataLoader,
    TestDataLoader,
    ResultsDataLoader,
    FileNotFoundError,
    InvalidDataError,
    DataLoadError
)
from processor import FunctionSelector, TestDataMapper, ProcessingError
from visualizer import AssignmentVisualizer


def main():
    """
    Main function implementing the assignment workflow.
    
    This function executes all steps required by the assignment:
    - Data loading
    - Function selection
    - Test data mapping
    - Visualization
    """
    print("=" * 80)
    print("CSEMDSPWP01 - Programming with Python Assignment")
    print("=" * 80)
    print()
    
    # Default paths - can be overridden with command-line arguments
    train_file = '/Users/mohamedahmed/Documents/Data/train.csv'
    ideal_file = '/Users/mohamedahmed/Documents/Data/ideal.csv'
    test_file = '/Users/mohamedahmed/Documents/Data/test.csv'
    
    # Allow command-line arguments for file paths
    if len(sys.argv) > 1:
        train_file = sys.argv[1]
    if len(sys.argv) > 2:
        ideal_file = sys.argv[2]
    if len(sys.argv) > 3:
        test_file = sys.argv[3]
    
    # Check if files exist
    for file_path in [train_file, ideal_file, test_file]:
        if not os.path.exists(file_path):
            print(f"Error: File not found: {file_path}")
            print("Usage: python main.py [train.csv] [ideal.csv] [test.csv]")
            sys.exit(1)
    
    try:
        # Step 1: Initialize database
        print("Step 1: Initializing database...")
        db_manager = DatabaseManager('sqlite:///assignment_db.sqlite')
        print("✓ Database initialized")
        print()
        
        # Step 2: Load training data
        print("Step 2: Loading training data...")
        training_loader = TrainingDataLoader(db_manager)
        try:
            train_count = training_loader.load_data(train_file)
            print(f"✓ Loaded {train_count} training data records")
        except (FileNotFoundError, InvalidDataError, DataLoadError) as e:
            print(f"✗ Error loading training data: {e}")
            sys.exit(1)
        print()
        
        # Step 3: Load ideal functions
        print("Step 3: Loading ideal functions...")
        ideal_loader = IdealDataLoader(db_manager)
        try:
            ideal_count = ideal_loader.load_data(ideal_file)
            print(f"✓ Loaded {ideal_count} ideal function records")
        except (FileNotFoundError, InvalidDataError, DataLoadError) as e:
            print(f"✗ Error loading ideal functions: {e}")
            sys.exit(1)
        print()
        
        # Step 4: Select 4 ideal functions using Least Squares
        print("Step 4: Selecting 4 ideal functions using Least Squares...")
        function_selector = FunctionSelector(db_manager)
        try:
            selected_functions = function_selector.select_ideal_functions()
            
            print("Selected ideal functions:")
            for training_func in range(1, 5):
                ideal_func_num = selected_functions[training_func]['ideal_func_number']
                sum_squared_dev = selected_functions[training_func]['sum_squared_deviation']
                max_dev = selected_functions[training_func]['max_deviation']
                print(f"  Training Function {training_func} → Ideal Function {ideal_func_num}")
                print(f"    Sum of squared deviations: {sum_squared_dev:.6f}")
                print(f"    Max deviation: {max_dev:.6f}")
            print("✓ Selection complete")
        except ProcessingError as e:
            print(f"✗ Error selecting ideal functions: {e}")
            sys.exit(1)
        print()
        
        # Step 5: Load test data
        print("Step 5: Loading test data...")
        test_loader = TestDataLoader(db_manager)
        try:
            test_data = test_loader.load_data(test_file)
            print(f"✓ Loaded {len(test_data)} test data points")
        except (FileNotFoundError, InvalidDataError, DataLoadError) as e:
            print(f"✗ Error loading test data: {e}")
            sys.exit(1)
        print()
        
        # Step 6: Map test data using sqrt(2) criterion
        print("Step 6: Mapping test data to ideal functions using sqrt(2) criterion...")
        test_mapper = TestDataMapper(db_manager)
        try:
            mapped_results = test_mapper.map_all_test_data(test_data, selected_functions)
            print(f"✓ Mapped {len(mapped_results)} out of {len(test_data)} test points")
            print(f"  (Points that meet the sqrt(2) criterion)")
        except ProcessingError as e:
            print(f"✗ Error mapping test data: {e}")
            sys.exit(1)
        print()
        
        # Step 7: Save results to database
        print("Step 7: Saving test results to database...")
        results_loader = ResultsDataLoader(db_manager)
        try:
            results_count = results_loader.load_data(mapped_results)
            print(f"✓ Saved {results_count} test results to database")
        except DataLoadError as e:
            print(f"✗ Error saving test results: {e}")
            sys.exit(1)
        print()
        
        # Step 8: Create visualizations
        print("Step 8: Creating visualizations...")
        try:
            visualizer = AssignmentVisualizer(db_manager)
            print("✓ Visualizations created (will open in browser)")
            print()
            
            # Create all visualizations
            visualizer.create_all_visualizations(
                selected_functions,
                output_filename='assignment_visualizations.html'
            )
            print("✓ Visualization saved to 'assignment_visualizations.html'")
        except Exception as e:
            print(f"✗ Error creating visualizations: {e}")
            import traceback
            traceback.print_exc()
        print()
        
        # Summary
        print("=" * 80)
        print("Assignment Processing Complete!")
        print("=" * 80)
        print()
        print("Summary:")
        print(f"  - Training data records: {train_count}")
        print(f"  - Ideal function records: {ideal_count}")
        print(f"  - Test data points: {len(test_data)}")
        print(f"  - Mapped test points: {len(mapped_results)}")
        print(f"  - Selected ideal functions: {len(selected_functions)}")
        print()
        print("Selected Ideal Functions:")
        for training_func in range(1, 5):
            ideal_func_num = selected_functions[training_func]['ideal_func_number']
            print(f"  Training {training_func} → Ideal {ideal_func_num}")
        print()
        print("Database file: assignment_db.sqlite")
        print("Visualization file: assignment_visualizations.html")
        print("=" * 80)
        
        # Cleanup
        db_manager.close()
        
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
