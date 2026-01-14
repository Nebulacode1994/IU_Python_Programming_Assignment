"""
Visualization module using Bokeh for assignment data.

This module provides classes for creating interactive visualizations
of training data, ideal functions, test data mappings, and deviations.
"""

import math
from typing import List, Dict, Optional, Tuple
from bokeh.plotting import figure, output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend
from bokeh.layouts import column, row, gridplot
from bokeh.io import curdoc

from models import DatabaseManager
from data_loader import TrainingDataLoader, IdealDataLoader, ResultsDataLoader


class BaseVisualizer:
    """
    Base class for visualizers.
    
    This class provides common functionality for all visualizers.
    """
    
    def __init__(self, title: str = "Plot", width: int = 800, height: int = 600):
        """
        Initialize the base visualizer.
        
        Args:
            title: Title of the plot
            width: Width of the plot in pixels
            height: Height of the plot in pixels
        """
        self.title = title
        self.width = width
        self.height = height
    
    def create_figure(
        self,
        x_axis_label: str = "X",
        y_axis_label: str = "Y",
        tools: Optional[str] = None
    ) -> figure:
        """
        Create a Bokeh figure with default settings.
        
        Args:
            x_axis_label: Label for x-axis
            y_axis_label: Label for y-axis
            tools: Comma-separated string of tools to include
            
        Returns:
            figure: Bokeh figure object
        """
        if tools is None:
            tools = "pan,wheel_zoom,box_zoom,reset,save,hover"
        
        p = figure(
            title=self.title,
            x_axis_label=x_axis_label,
            y_axis_label=y_axis_label,
            width=self.width,
            height=self.height,
            tools=tools
        )
        return p


class AssignmentVisualizer(BaseVisualizer):
    """
    Visualizer for assignment data.
    
    Creates visualizations for:
    - Training data and selected ideal functions
    - Test data and their mappings
    - Deviation analysis
    """
    
    # Color palette for different functions
    COLORS = [
        "#1f77b4",  # blue
        "#ff7f0e",  # orange
        "#2ca02c",  # green
        "#d62728",  # red
        "#9467bd",  # purple
        "#8c564b",  # brown
        "#e377c2",  # pink
        "#7f7f7f",  # gray
        "#bcbd22",  # olive
        "#17becf"   # cyan
    ]
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize the assignment visualizer.
        
        Args:
            db_manager: DatabaseManager instance
        """
        super().__init__("Assignment Visualizations", 1000, 700)
        self.db_manager = db_manager
        self.training_loader = TrainingDataLoader(db_manager)
        self.ideal_loader = IdealDataLoader(db_manager)
        self.results_loader = ResultsDataLoader(db_manager)
    
    def _get_training_data(self) -> Dict[int, List[Tuple[float, float]]]:
        """
        Get training data as x-y pairs for each training function.
        
        Returns:
            Dict mapping training function number (1-4) to list of (x, y) tuples
        """
        training_data = self.training_loader.get_all_data()
        
        result = {
            1: [(record.x, record.y1) for record in training_data],
            2: [(record.x, record.y2) for record in training_data],
            3: [(record.x, record.y3) for record in training_data],
            4: [(record.x, record.y4) for record in training_data]
        }
        
        return result
    
    def _get_ideal_function_data(self, function_number: int) -> List[Tuple[float, float]]:
        """
        Get ideal function data as x-y pairs.
        
        Args:
            function_number: Ideal function number (1-50)
            
        Returns:
            List of (x, y) tuples
        """
        return self.ideal_loader.get_function_data(function_number)
    
    def create_training_and_ideal_plot(
        self,
        selected_functions: Dict[int, Dict[str, any]]
    ) -> figure:
        """
        Create plot showing training data and selected ideal functions.
        
        Args:
            selected_functions: Dictionary from FunctionSelector.select_ideal_functions()
            
        Returns:
            figure: Bokeh figure with training and ideal functions
        """
        p = self.create_figure(
            "X",
            "Y",
            "pan,wheel_zoom,box_zoom,reset,save,hover"
        )
        p.title.text = "Training Data and Selected Ideal Functions"
        
        # Get training data
        training_data = self._get_training_data()
        
        # Add hover tool
        hover = HoverTool(tooltips=[("X", "@x"), ("Y", "@y")])
        p.add_tools(hover)
        
        # Plot each training function and its corresponding ideal function
        for train_func_num in range(1, 5):
            color = self.COLORS[(train_func_num - 1) % len(self.COLORS)]
            ideal_func_num = selected_functions[train_func_num]['ideal_func_number']
            
            # Plot training data
            train_xy = training_data[train_func_num]
            train_x = [x for x, y in train_xy]
            train_y = [y for x, y in train_xy]
            
            train_source = ColumnDataSource(data=dict(x=train_x, y=train_y))
            p.circle(
                'x', 'y',
                source=train_source,
                size=5,
                color=color,
                alpha=0.7,
                legend_label=f'Training Function {train_func_num}'
            )
            
            # Plot ideal function
            ideal_xy = self._get_ideal_function_data(ideal_func_num)
            ideal_x = [x for x, y in ideal_xy]
            ideal_y = [y for x, y in ideal_xy]
            
            ideal_source = ColumnDataSource(data=dict(x=ideal_x, y=ideal_y))
            p.line(
                'x', 'y',
                source=ideal_source,
                line_width=2,
                color=color,
                alpha=0.8,
                line_dash='dashed',
                legend_label=f'Ideal Function {ideal_func_num}'
            )
        
        p.legend.location = "top_left"
        p.legend.click_policy = "hide"
        
        return p
    
    def create_test_mapping_plot(
        self,
        selected_functions: Dict[int, Dict[str, any]]
    ) -> figure:
        """
        Create plot showing test data and their mappings to ideal functions.
        
        Args:
            selected_functions: Dictionary from FunctionSelector.select_ideal_functions()
            
        Returns:
            figure: Bokeh figure with test data and mappings
        """
        p = self.create_figure(
            "X",
            "Y",
            "pan,wheel_zoom,box_zoom,reset,save,hover"
        )
        p.title.text = "Test Data Mappings to Ideal Functions"
        
        # Get test results
        results = self.results_loader.get_all_results()
        
        if not results:
            p.title.text = "Test Data Mappings (No mappings found)"
            return p
        
        # Group results by ideal function
        by_ideal_func = {}
        for result in results:
            ideal_func = result.ideal_func_number
            if ideal_func not in by_ideal_func:
                by_ideal_func[ideal_func] = []
            by_ideal_func[ideal_func].append(result)
        
        # Plot each ideal function with its mapped test points
        legend_items = []
        for idx, (ideal_func_num, test_results) in enumerate(by_ideal_func.items()):
            color = self.COLORS[idx % len(self.COLORS)]
            
            # Plot ideal function
            ideal_xy = self._get_ideal_function_data(ideal_func_num)
            ideal_x = [x for x, y in ideal_xy]
            ideal_y = [y for x, y in ideal_xy]
            
            ideal_source = ColumnDataSource(data=dict(x=ideal_x, y=ideal_y))
            ideal_line = p.line(
                'x', 'y',
                source=ideal_source,
                line_width=2,
                color=color,
                alpha=0.6,
                line_dash='dashed'
            )
            legend_items.append((f'Ideal Function {ideal_func_num}', [ideal_line]))
            
            # Plot test points
            test_x = [r.x for r in test_results]
            test_y = [r.y for r in test_results]
            
            test_source = ColumnDataSource(data=dict(
                x=test_x,
                y=test_y,
                delta_y=[r.delta_y for r in test_results]
            ))
            
            test_points = p.circle(
                'x', 'y',
                source=test_source,
                size=8,
                color=color,
                alpha=0.8,
                legend_label=f'Test Points (Ideal {ideal_func_num})'
            )
            legend_items.append((f'Test Points (Ideal {ideal_func_num})', [test_points]))
        
        # Create legend
        legend = Legend(items=legend_items, location="top_left")
        p.add_layout(legend, 'right')
        p.legend.click_policy = "hide"
        
        # Add hover tool
        hover = HoverTool(
            tooltips=[
                ("X", "@x"),
                ("Y", "@y"),
                ("Delta Y", "@delta_y{0.0000}")
            ]
        )
        p.add_tools(hover)
        
        return p
    
    def create_deviation_plot(
        self,
        selected_functions: Dict[int, Dict[str, any]]
    ) -> figure:
        """
        Create plot showing deviation analysis.
        
        Args:
            selected_functions: Dictionary from FunctionSelector.select_ideal_functions()
            
        Returns:
            figure: Bokeh figure with deviation analysis
        """
        p = self.create_figure(
            "Test Point Index",
            "Absolute Deviation (Delta Y)",
            "pan,wheel_zoom,box_zoom,reset,save,hover"
        )
        p.title.text = "Deviation Analysis for Mapped Test Points"
        
        # Get test results
        results = self.results_loader.get_all_results()
        
        if not results:
            p.title.text = "Deviation Analysis (No data)"
            return p
        
        # Prepare data for plotting
        indices = list(range(len(results)))
        deviations = [result.delta_y for result in results]
        ideal_funcs = [result.ideal_func_number for result in results]
        
        # Color by ideal function
        colors = [self.COLORS[ideal_func % len(self.COLORS)] for ideal_func in ideal_funcs]
        
        source = ColumnDataSource(data=dict(
            index=indices,
            delta_y=deviations,
            ideal_func=ideal_funcs,
            x=[r.x for r in results],
            y=[r.y for r in results]
        ))
        
        p.circle(
            'index', 'delta_y',
            source=source,
            size=8,
            color=colors,
            alpha=0.7,
            legend_label='Deviations'
        )
        
        # Add hover tool
        hover = HoverTool(
            tooltips=[
                ("Index", "@index"),
                ("Delta Y", "@delta_y{0.0000}"),
                ("Ideal Func", "@ideal_func"),
                ("Test X", "@x"),
                ("Test Y", "@y")
            ]
        )
        p.add_tools(hover)
        
        p.legend.location = "top_left"
        
        return p
    
    def create_max_deviation_threshold_plot(
        self,
        selected_functions: Dict[int, Dict[str, any]]
    ) -> figure:
        """
        Create plot showing max deviation thresholds with sqrt(2) factor.
        
        Args:
            selected_functions: Dictionary from FunctionSelector.select_ideal_functions()
            
        Returns:
            figure: Bokeh figure showing thresholds
        """
        p = self.create_figure(
            "Training Function",
            "Maximum Deviation × √2",
            "pan,wheel_zoom,box_zoom,reset,save,hover"
        )
        p.title.text = "Maximum Deviation Thresholds (for Test Data Mapping)"
        
        sqrt_2 = math.sqrt(2)
        train_funcs = list(range(1, 5))
        max_deviations = [
            selected_functions[i]['max_deviation'] for i in train_funcs
        ]
        thresholds = [max_dev * sqrt_2 for max_dev in max_deviations]
        
        source = ColumnDataSource(data=dict(
            train_func=[f'Training {i}' for i in train_funcs],
            max_deviation=max_deviations,
            threshold=thresholds
        ))
        
        p.vbar(
            x='train_func',
            top='threshold',
            source=source,
            width=0.6,
            color=self.COLORS[0],
            alpha=0.7,
            legend_label='Threshold (Max Dev × √2)'
        )
        
        # Add hover tool
        hover = HoverTool(
            tooltips=[
                ("Training Function", "@train_func"),
                ("Max Deviation", "@max_deviation{0.0000}"),
                ("Threshold (×√2)", "@threshold{0.0000}")
            ]
        )
        p.add_tools(hover)
        
        p.xaxis.major_label_orientation = 45
        p.legend.location = "top_left"
        
        return p
    
    def create_all_visualizations(
        self,
        selected_functions: Dict[int, Dict[str, any]],
        output_filename: str = 'assignment_visualizations.html'
    ) -> None:
        """
        Create all visualizations and save to HTML file.
        
        Args:
            selected_functions: Dictionary from FunctionSelector.select_ideal_functions()
            output_filename: Output HTML filename
        """
        output_file(output_filename, title="Assignment Visualizations")
        
        # Create individual plots
        plot1 = self.create_training_and_ideal_plot(selected_functions)
        plot2 = self.create_test_mapping_plot(selected_functions)
        plot3 = self.create_deviation_plot(selected_functions)
        plot4 = self.create_max_deviation_threshold_plot(selected_functions)
        
        # Arrange plots in a grid
        layout = gridplot(
            [[plot1, plot2], [plot3, plot4]],
            toolbar_location='right',
            sizing_mode='scale_width'
        )
        
        # Save to file
        save(layout)
        print(f"Visualizations saved to {output_filename}")
