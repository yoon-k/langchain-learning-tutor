"""
Subject Curriculum - Comprehensive knowledge base for various subjects.

Pure-Python data layer used by the tutoring agent and tools. Modernized for
Python 3.12 typing (PEP 585/604).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class DifficultyLevel(Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class SubjectCategory(Enum):
    MATHEMATICS = "mathematics"
    SCIENCE = "science"
    PROGRAMMING = "programming"
    LANGUAGE = "language"
    HISTORY = "history"
    BUSINESS = "business"


@dataclass
class Concept:
    """A single learning concept."""
    id: str
    name: str
    description: str
    difficulty: DifficultyLevel
    prerequisites: list[str] = field(default_factory=list)
    learning_objectives: list[str] = field(default_factory=list)
    key_points: list[str] = field(default_factory=list)
    examples: list[dict[str, str]] = field(default_factory=list)
    practice_problems: list[dict[str, Any]] = field(default_factory=list)
    common_mistakes: list[str] = field(default_factory=list)
    tips: list[str] = field(default_factory=list)


@dataclass
class Topic:
    """A topic containing multiple concepts."""
    id: str
    name: str
    description: str
    concepts: list[Concept] = field(default_factory=list)
    estimated_hours: float = 1.0


@dataclass
class Subject:
    """A complete subject curriculum."""
    id: str
    name: str
    category: SubjectCategory
    description: str
    topics: list[Topic] = field(default_factory=list)


# =============================================================================
# MATHEMATICS CURRICULUM
# =============================================================================

ALGEBRA_CONCEPTS = [
    Concept(
        id="alg_variables",
        name="Variables and Expressions",
        description=(
            "Understanding variables as symbols representing unknown quantities "
            "and how to form algebraic expressions."
        ),
        difficulty=DifficultyLevel.BEGINNER,
        prerequisites=[],
        learning_objectives=[
            "Define what a variable is",
            "Write algebraic expressions from word problems",
            "Evaluate expressions by substituting values",
        ],
        key_points=[
            "A variable is a symbol (usually a letter) that represents an unknown value",
            "An expression combines variables, numbers, and operations",
            "The coefficient is the number multiplied by a variable",
            "Like terms have the same variable raised to the same power",
        ],
        examples=[
            {
                "problem": "Write an expression for 'five more than a number x'",
                "solution": "x + 5",
            },
            {"problem": "Evaluate 3x + 2 when x = 4", "solution": "3(4) + 2 = 12 + 2 = 14"},
            {"problem": "Identify the coefficient in 7y", "solution": "The coefficient is 7"},
        ],
        practice_problems=[
            {
                "question": "Write an expression for 'twice a number decreased by 3'",
                "answer": "2x - 3",
                "hint": "Twice means multiply by 2",
            },
            {
                "question": "Evaluate 2x^2 + 3x - 1 when x = 2",
                "answer": "13",
                "hint": "Substitute 2 for x and follow order of operations",
            },
            {
                "question": "Combine like terms: 4x + 3y + 2x - y",
                "answer": "6x + 2y",
                "hint": "Group terms with the same variable",
            },
        ],
        common_mistakes=[
            "Forgetting that 'x' alone has a coefficient of 1",
            "Combining unlike terms (e.g., adding 2x + 3y to get 5xy)",
            "Forgetting order of operations when evaluating",
        ],
        tips=[
            "Always write what the variable represents",
            "Use parentheses to stay organized",
            "Check your work by substituting simple numbers",
        ],
    ),
    Concept(
        id="alg_equations",
        name="Solving Linear Equations",
        description="Techniques for solving equations with one variable.",
        difficulty=DifficultyLevel.BEGINNER,
        prerequisites=["alg_variables"],
        learning_objectives=[
            "Solve one-step equations",
            "Solve two-step equations",
            "Solve equations with variables on both sides",
        ],
        key_points=[
            "An equation states that two expressions are equal",
            "Use inverse operations to isolate the variable",
            "Whatever you do to one side, do to the other",
            "Check your solution by substituting back",
        ],
        examples=[
            {"problem": "Solve: x + 5 = 12", "solution": "x + 5 - 5 = 12 - 5 -> x = 7"},
            {"problem": "Solve: 3x = 21", "solution": "3x/3 = 21/3 -> x = 7"},
            {
                "problem": "Solve: 2x + 3 = 11",
                "solution": "2x + 3 - 3 = 11 - 3 -> 2x = 8 -> x = 4",
            },
        ],
        practice_problems=[
            {
                "question": "Solve: x - 7 = 15",
                "answer": "x = 22",
                "hint": "Add 7 to both sides",
            },
            {
                "question": "Solve: 4x + 5 = 21",
                "answer": "x = 4",
                "hint": "First subtract 5, then divide by 4",
            },
            {
                "question": "Solve: 3x - 2 = x + 6",
                "answer": "x = 4",
                "hint": "Get all x terms on one side first",
            },
        ],
        common_mistakes=[
            "Forgetting to perform the same operation on both sides",
            "Sign errors when moving terms",
            "Dividing incorrectly (divide EVERY term)",
        ],
        tips=[
            "Write each step clearly",
            "Always check by plugging the answer back in",
            "Undo operations in reverse order (PEMDAS backwards)",
        ],
    ),
    Concept(
        id="alg_quadratic",
        name="Quadratic Equations",
        description="Solving equations of the form ax^2 + bx + c = 0.",
        difficulty=DifficultyLevel.INTERMEDIATE,
        prerequisites=["alg_equations"],
        learning_objectives=[
            "Factor quadratic expressions",
            "Solve by factoring",
            "Use the quadratic formula",
            "Understand the discriminant",
        ],
        key_points=[
            "Standard form: ax^2 + bx + c = 0",
            "Quadratic formula: x = (-b +/- sqrt(b^2-4ac)) / 2a",
            "Discriminant (b^2-4ac) determines number of solutions",
            "If discriminant > 0: two real solutions",
            "If discriminant = 0: one real solution",
            "If discriminant < 0: no real solutions",
        ],
        examples=[
            {
                "problem": "Factor: x^2 + 5x + 6",
                "solution": "(x + 2)(x + 3) - find two numbers that multiply to 6 and add to 5",
            },
            {"problem": "Solve: x^2 - 4 = 0", "solution": "(x+2)(x-2) = 0 -> x = -2 or x = 2"},
            {
                "problem": "Solve using quadratic formula: x^2 + 2x - 3 = 0",
                "solution": (
                    "a=1, b=2, c=-3 -> x = (-2 +/- sqrt(16))/2 = (-2 +/- 4)/2 "
                    "-> x = 1 or x = -3"
                ),
            },
        ],
        practice_problems=[
            {
                "question": "Factor: x^2 - 7x + 12",
                "answer": "(x-3)(x-4)",
                "hint": "Find two numbers that multiply to 12 and add to -7",
            },
            {
                "question": "Solve: x^2 - 9 = 0",
                "answer": "x = 3 or x = -3",
                "hint": "This is a difference of squares",
            },
            {
                "question": "Use the quadratic formula: 2x^2 + 5x - 3 = 0",
                "answer": "x = 0.5 or x = -3",
                "hint": "a=2, b=5, c=-3",
            },
        ],
        common_mistakes=[
            "Sign errors in the quadratic formula",
            "Forgetting the +/- (missing one solution)",
            "Not setting the equation equal to zero first",
            "Arithmetic errors with the discriminant",
        ],
        tips=[
            "Always try factoring first - it's faster when it works",
            "Double-check your a, b, c values before using the formula",
            "Calculate the discriminant separately to avoid errors",
        ],
    ),
]

PYTHON_CONCEPTS = [
    Concept(
        id="py_basics",
        name="Python Basics",
        description="Fundamental Python syntax and data types.",
        difficulty=DifficultyLevel.BEGINNER,
        prerequisites=[],
        learning_objectives=[
            "Understand Python syntax",
            "Use basic data types",
            "Write and run Python programs",
            "Use variables and operators",
        ],
        key_points=[
            "Python uses indentation for code blocks",
            "Variables don't need type declarations",
            "Basic types: int, float, str, bool",
            "Use print() to output values",
            "Comments start with #",
        ],
        examples=[
            {
                "problem": "Declare a variable and print it",
                "solution": "name = 'Alice'\nprint(name)",
            },
            {
                "problem": "Basic arithmetic",
                "solution": (
                    "x = 10\ny = 3\nprint(x + y)  # 13\nprint(x / y)  # 3.333...\n"
                    "print(x // y)  # 3 (integer division)"
                ),
            },
            {
                "problem": "String formatting",
                "solution": "age = 25\nprint(f'I am {age} years old')",
            },
        ],
        practice_problems=[
            {
                "question": "Create a variable storing your age and print a greeting",
                "answer": "age = 20\nprint(f'Hello, I am {age} years old')",
                "hint": "Use f-strings for formatting",
            },
            {
                "question": "Calculate the area of a rectangle with width=5, height=3",
                "answer": "width = 5\nheight = 3\narea = width * height\nprint(area)  # 15",
                "hint": "Area = width * height",
            },
            {
                "question": "What's the output of 17 // 5?",
                "answer": "3",
                "hint": "// is integer division (floor division)",
            },
        ],
        common_mistakes=[
            "Forgetting indentation in code blocks",
            "Using = instead of == for comparison",
            "Mixing tabs and spaces",
            "Not using quotes for strings",
        ],
        tips=[
            "Use meaningful variable names",
            "Start simple and build up",
            "Test your code frequently",
            "Use the Python interpreter to experiment",
        ],
    ),
    Concept(
        id="py_functions",
        name="Functions in Python",
        description="Creating and using functions to organize code.",
        difficulty=DifficultyLevel.BEGINNER,
        prerequisites=["py_basics"],
        learning_objectives=[
            "Define functions with def",
            "Use parameters and return values",
            "Understand scope",
            "Use default and keyword arguments",
        ],
        key_points=[
            "Functions are defined with 'def' keyword",
            "Parameters receive input, return sends output",
            "Functions should do one thing well",
            "Local variables exist only inside the function",
            "Docstrings document what a function does",
        ],
        examples=[
            {
                "problem": "Simple function",
                "solution": (
                    "def greet(name):\n    return f'Hello, {name}!'\n\n"
                    "print(greet('Alice'))  # Hello, Alice!"
                ),
            },
            {
                "problem": "Default parameters",
                "solution": (
                    "def power(base, exp=2):\n    return base ** exp\n\n"
                    "print(power(3))    # 9\nprint(power(3, 3))  # 27"
                ),
            },
            {
                "problem": "Multiple return values",
                "solution": (
                    "def min_max(numbers):\n    return min(numbers), max(numbers)\n\n"
                    "lo, hi = min_max([1, 5, 3, 9, 2])"
                ),
            },
        ],
        practice_problems=[
            {
                "question": "Write a function that calculates the area of a circle",
                "answer": (
                    "import math\ndef circle_area(radius):\n    return math.pi * radius ** 2"
                ),
                "hint": "Area = pi * r^2",
            },
            {
                "question": "Write a function that returns True if a number is even",
                "answer": "def is_even(n):\n    return n % 2 == 0",
                "hint": "Use the modulo operator %",
            },
            {
                "question": "Write a function with a default greeting message",
                "answer": "def greet(name, msg='Hello'):\n    return f'{msg}, {name}!'",
                "hint": "Put default values after required parameters",
            },
        ],
        common_mistakes=[
            "Forgetting to return a value",
            "Modifying global variables unintentionally",
            "Putting default arguments before required ones",
            "Forgetting the colon after def statement",
        ],
        tips=[
            "Keep functions short and focused",
            "Use descriptive function names",
            "Add docstrings to explain purpose",
            "Test functions independently",
        ],
    ),
    Concept(
        id="py_lists",
        name="Lists and List Comprehension",
        description="Working with Python lists and efficient list creation.",
        difficulty=DifficultyLevel.INTERMEDIATE,
        prerequisites=["py_basics", "py_functions"],
        learning_objectives=[
            "Create and manipulate lists",
            "Use list methods",
            "Write list comprehensions",
            "Understand slicing",
        ],
        key_points=[
            "Lists are ordered, mutable collections",
            "Access elements with index (0-based)",
            "Common methods: append, insert, remove, pop",
            "List comprehension: [expr for item in iterable if condition]",
            "Slicing: list[start:stop:step]",
        ],
        examples=[
            {
                "problem": "Basic list operations",
                "solution": (
                    "nums = [1, 2, 3]\nnums.append(4)\nnums.insert(0, 0)\n"
                    "print(nums)  # [0, 1, 2, 3, 4]"
                ),
            },
            {
                "problem": "List comprehension",
                "solution": (
                    "squares = [x**2 for x in range(1, 6)]\n"
                    "print(squares)  # [1, 4, 9, 16, 25]"
                ),
            },
            {
                "problem": "Filtering with comprehension",
                "solution": (
                    "evens = [x for x in range(10) if x % 2 == 0]\n"
                    "print(evens)  # [0, 2, 4, 6, 8]"
                ),
            },
        ],
        practice_problems=[
            {
                "question": "Create a list of cubes from 1 to 5",
                "answer": "[x**3 for x in range(1, 6)]  # [1, 8, 27, 64, 125]",
                "hint": "Use list comprehension with x**3",
            },
            {
                "question": "Get every other element from [1,2,3,4,5,6]",
                "answer": "[1, 3, 5] using nums[::2]",
                "hint": "Use slicing with step 2",
            },
            {
                "question": "Filter strings longer than 3 characters",
                "answer": "[s for s in words if len(s) > 3]",
                "hint": "Add an if condition to the comprehension",
            },
        ],
        common_mistakes=[
            "Off-by-one errors with indices",
            "Modifying a list while iterating",
            "Confusing append (adds one item) with extend (adds multiple)",
            "Forgetting that slicing creates a new list",
        ],
        tips=[
            "Use enumerate() when you need both index and value",
            "List comprehensions are more Pythonic than loops for simple transforms",
            "Use negative indices to access from the end",
            "Consider generators for very large sequences",
        ],
    ),
    Concept(
        id="py_oop",
        name="Object-Oriented Programming",
        description="Classes, objects, inheritance, and encapsulation in Python.",
        difficulty=DifficultyLevel.INTERMEDIATE,
        prerequisites=["py_functions", "py_lists"],
        learning_objectives=[
            "Define classes and create objects",
            "Use __init__ and instance methods",
            "Implement inheritance",
            "Understand encapsulation",
        ],
        key_points=[
            "A class is a blueprint for objects",
            "__init__ is the constructor method",
            "self refers to the current instance",
            "Inheritance allows code reuse",
            "Use @property for getters/setters",
        ],
        examples=[
            {
                "problem": "Basic class",
                "solution": (
                    "class Dog:\n    def __init__(self, name):\n        self.name = name\n"
                    "    def bark(self):\n        return f'{self.name} says woof!'\n\n"
                    "my_dog = Dog('Buddy')\nprint(my_dog.bark())"
                ),
            },
            {
                "problem": "Inheritance",
                "solution": (
                    "class Animal:\n    def __init__(self, name):\n        self.name = name\n\n"
                    "class Cat(Animal):\n    def meow(self):\n"
                    "        return f'{self.name} says meow!'"
                ),
            },
            {
                "problem": "Property decorator",
                "solution": (
                    "class Circle:\n    def __init__(self, radius):\n"
                    "        self._radius = radius\n    @property\n    def area(self):\n"
                    "        return 3.14159 * self._radius ** 2"
                ),
            },
        ],
        practice_problems=[
            {
                "question": "Create a BankAccount class with deposit and withdraw methods",
                "answer": (
                    "class BankAccount:\n    def __init__(self, balance=0):\n"
                    "        self.balance = balance\n    def deposit(self, amount):\n"
                    "        self.balance += amount\n    def withdraw(self, amount):\n"
                    "        if amount <= self.balance:\n            self.balance -= amount"
                ),
                "hint": "Track balance as instance variable",
            },
            {
                "question": "Create a Student class that inherits from Person",
                "answer": (
                    "class Student(Person):\n    def __init__(self, name, student_id):\n"
                    "        super().__init__(name)\n        self.student_id = student_id"
                ),
                "hint": "Use super().__init__() to call parent constructor",
            },
            {
                "question": "Add a read-only property for full_name",
                "answer": (
                    "@property\ndef full_name(self):\n"
                    "    return f'{self.first_name} {self.last_name}'"
                ),
                "hint": "Use @property decorator without setter",
            },
        ],
        common_mistakes=[
            "Forgetting self in method definitions",
            "Not calling super().__init__() in child class",
            "Confusing class variables with instance variables",
            "Making everything public (no encapsulation)",
        ],
        tips=[
            "Start with simple classes, add complexity as needed",
            "Use composition over inheritance when appropriate",
            "Keep classes focused on a single responsibility",
            "Use dataclasses for simple data containers",
        ],
    ),
]

# Create Topics
ALGEBRA_TOPICS = [
    Topic(
        id="algebra_foundations",
        name="Algebra Foundations",
        description="Core algebraic concepts and operations",
        concepts=[c for c in ALGEBRA_CONCEPTS if c.difficulty == DifficultyLevel.BEGINNER],
        estimated_hours=8.0,
    ),
    Topic(
        id="algebra_advanced",
        name="Advanced Algebra",
        description="Quadratics, polynomials, and advanced equations",
        concepts=[c for c in ALGEBRA_CONCEPTS if c.difficulty == DifficultyLevel.INTERMEDIATE],
        estimated_hours=12.0,
    ),
]

PYTHON_TOPICS = [
    Topic(
        id="python_fundamentals",
        name="Python Fundamentals",
        description="Basic Python programming concepts",
        concepts=[c for c in PYTHON_CONCEPTS if c.difficulty == DifficultyLevel.BEGINNER],
        estimated_hours=10.0,
    ),
    Topic(
        id="python_intermediate",
        name="Intermediate Python",
        description="Lists, comprehensions, and OOP",
        concepts=[c for c in PYTHON_CONCEPTS if c.difficulty == DifficultyLevel.INTERMEDIATE],
        estimated_hours=15.0,
    ),
]

# Create Subjects
SUBJECTS: dict[str, Subject] = {
    "algebra": Subject(
        id="algebra",
        name="Algebra",
        category=SubjectCategory.MATHEMATICS,
        description="From basic equations to advanced polynomials",
        topics=ALGEBRA_TOPICS,
    ),
    "python": Subject(
        id="python",
        name="Python Programming",
        category=SubjectCategory.PROGRAMMING,
        description="Learn Python from basics to advanced concepts",
        topics=PYTHON_TOPICS,
    ),
}


def get_subject(subject_id: str) -> Subject | None:
    """Get a subject by ID."""
    return SUBJECTS.get(subject_id)


def get_concept(subject_id: str, concept_id: str) -> Concept | None:
    """Get a specific concept."""
    subject = SUBJECTS.get(subject_id)
    if not subject:
        return None

    for topic in subject.topics:
        for concept in topic.concepts:
            if concept.id == concept_id:
                return concept
    return None


def get_all_subjects() -> list[Subject]:
    """Get all available subjects."""
    return list(SUBJECTS.values())


def get_concepts_by_difficulty(
    subject_id: str,
    difficulty: DifficultyLevel,
) -> list[Concept]:
    """Get concepts filtered by difficulty."""
    subject = SUBJECTS.get(subject_id)
    if not subject:
        return []

    concepts: list[Concept] = []
    for topic in subject.topics:
        for concept in topic.concepts:
            if concept.difficulty == difficulty:
                concepts.append(concept)
    return concepts
