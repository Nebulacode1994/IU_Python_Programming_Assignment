from sqlalchemy import Column, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase

# 1. the starting point for all our tables

class Base(DeclarativeBase):
    """Base class for SQLALchemy declarative models."""
    pass
# 2. table for your trianing data (x1,y1,y2,y3,y4)
class TrainingData(Base):
    """Table schema for the training data(x, y1 ,y2, y3, y4)"""
    __tablename__ = "training_data"
    x = Column(Float, primary_key=True)
    y1 = Column(Float)
    y2 = Column(Float)
    y3 = Column(Float)
    y4 = Column(Float)
    
class IdealData(Base):
    "table  schema for the 50 ideal functions"""
    __tablename__ = "ideal_functions"
    x = Column(Float, primary_key=True)
    # Dynamically defining y1 through y50
    pass
for i in range(1, 51):
    setattr(IdealData, f'y{i}', Column(Float))
   
    
class TestResults(Base):
    """Table schema for the mapped test results and deviations"""
    __tablename__ = "test_results"
    x = Column(Float, primary_key=True)
    y = Column(Float, primary_key=True)
    delta_y = Column(Float)
    ideal_function_no = Column(String)
    
