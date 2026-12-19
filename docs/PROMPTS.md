# Prompt variants (exact text; <...> = task content inserted verbatim)


## P0: original (main study, already generated)

**System message**
```
You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests.
```

**User message, HumanEval+**
```
### Question:
Complete the following Python function so that it satisfies its docstring.

```python
<FUNCTION STUB WITH DOCSTRING, verbatim>
```

### Format: Write the complete function (including the signature and any needed imports) and enclose your code within delimiters.

### Answer: (use the provided format with backticks)
```

**User message, MBPP+**
```
### Question:
<PROBLEM TEXT + EXAMPLE ASSERT, verbatim>

### Format: Write a self-contained Python solution defining the function `<entry_point>` and enclose your code within delimiters.

### Answer: (use the provided format with backticks)
```

**User message, LiveCodeBench, functional (starter code)**
```
### Question:
<PROBLEM STATEMENT, verbatim>

### Format: You will use the following starter code to write the solution to the problem and enclose your code within delimiters.
```python
<STARTER CODE, verbatim>
```

### Answer: (use the provided format with backticks)
```

**User message, LiveCodeBench, stdin**
```
### Question:
<PROBLEM STATEMENT, verbatim>

### Format: Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes output to STDOUT.
```python
# YOUR CODE HERE
```

### Answer: (use the provided format with backticks)
```


## P1: paraphrase 1: same layout, reworded

**System message**
```
You are a skilled Python developer. You will receive a programming problem and must write a correct Python program that meets the specification and passes every test.
```

**User message, HumanEval+**
```
### Problem:
Implement the Python function below so that it does what its docstring describes.

```python
<FUNCTION STUB WITH DOCSTRING, verbatim>
```

### Output format: Give the full function (with its signature and any imports it needs) inside a code block.

### Solution: (write it in the requested format, using backticks)
```

**User message, MBPP+**
```
### Problem:
<PROBLEM TEXT + EXAMPLE ASSERT, verbatim>

### Output format: Give a self-contained Python solution that defines the function `<entry_point>`, inside a code block.

### Solution: (write it in the requested format, using backticks)
```

**User message, LiveCodeBench, functional (starter code)**
```
### Problem:
<PROBLEM STATEMENT, verbatim>

### Output format: Build your solution on the starter code below and put your code inside a code block.
```python
<STARTER CODE, verbatim>
```

### Solution: (write it in the requested format, using backticks)
```

**User message, LiveCodeBench, stdin**
```
### Problem:
<PROBLEM STATEMENT, verbatim>

### Output format: Your program must read the input from standard input, solve the problem and print the answer to standard output (do not test directly on the sample inputs). Put your code inside a code block as shown below. Make sure that, when the program runs, it reads the input, runs the algorithm and writes the output to STDOUT.
```python
# YOUR CODE HERE
```

### Solution: (write it in the requested format, using backticks)
```


## P2: paraphrase 2: plain prose, instruction first

**System message**
```
You are an experienced software engineer who writes Python. Given a problem description, you write a Python program that solves it correctly and passes all of its tests.
```

**User message, HumanEval+**
```
Please complete the Python function below so that it behaves exactly as its docstring describes. Reply with the complete function, including its signature and any imports it needs, in a ```python code block.

```python
<FUNCTION STUB WITH DOCSTRING, verbatim>
```
```

**User message, MBPP+**
```
Please solve the following problem in Python. Your answer should be a self-contained solution that defines a function named `<entry_point>`. Reply with the code in a ```python code block.

<PROBLEM TEXT + EXAMPLE ASSERT, verbatim>
```

**User message, LiveCodeBench, functional (starter code)**
```
Please solve the following problem in Python, starting from the starter code given after the problem. Reply with your code in a ```python code block.

<PROBLEM STATEMENT, verbatim>

Starter code:
```python
<STARTER CODE, verbatim>
```
```

**User message, LiveCodeBench, stdin**
```
Please solve the following problem in Python. Your program should read its input from standard input and write the answer to standard output; it should run the algorithm on whatever input it receives rather than testing directly on the sample inputs. Reply with the complete program in a ```python code block.

<PROBLEM STATEMENT, verbatim>
```


## P3: paraphrase 3: labelled blocks + requirement list

**System message**
```
Role: expert Python programmer.
Goal: write a correct Python program that satisfies the given problem specification and passes all tests.
```

**User message, HumanEval+**
```
Task: complete the function below so that it satisfies its docstring.

```python
<FUNCTION STUB WITH DOCSTRING, verbatim>
```

Requirements:
- Return the complete function, including its signature and any required imports.
- Put the code in a fenced code block (```python ... ```).
```

**User message, MBPP+**
```
Problem statement:
<PROBLEM TEXT + EXAMPLE ASSERT, verbatim>

Requirements:
- Provide a self-contained Python solution.
- Define the function `<entry_point>`.
- Put the code in a fenced code block (```python ... ```).
```

**User message, LiveCodeBench, functional (starter code)**
```
Problem statement:
<PROBLEM STATEMENT, verbatim>

Starter code:
```python
<STARTER CODE, verbatim>
```

Requirements:
- Write the solution using the starter code above.
- Put the code in a fenced code block (```python ... ```).
```

**User message, LiveCodeBench, stdin**
```
Problem statement:
<PROBLEM STATEMENT, verbatim>

Requirements:
- Read the input from standard input (STDIN) and write the answer to standard output (STDOUT).
- Do not test directly on the sample inputs; the program must run the algorithm on the input it receives.
- Put the code in a fenced code block (```python ... ```).
```


## I1: intent: concise

**System message**
```
You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests.
```

**User message, HumanEval+**
```
### Question:
Complete the following Python function so that it satisfies its docstring.

```python
<FUNCTION STUB WITH DOCSTRING, verbatim>
```

### Format: Write the complete function (including the signature and any needed imports) and enclose your code within delimiters.

### Style: Keep the solution as short and concise as possible while keeping it correct.

### Answer: (use the provided format with backticks)
```

**User message, MBPP+**
```
### Question:
<PROBLEM TEXT + EXAMPLE ASSERT, verbatim>

### Format: Write a self-contained Python solution defining the function `<entry_point>` and enclose your code within delimiters.

### Style: Keep the solution as short and concise as possible while keeping it correct.

### Answer: (use the provided format with backticks)
```

**User message, LiveCodeBench, functional (starter code)**
```
### Question:
<PROBLEM STATEMENT, verbatim>

### Format: You will use the following starter code to write the solution to the problem and enclose your code within delimiters.
```python
<STARTER CODE, verbatim>
```

### Style: Keep the solution as short and concise as possible while keeping it correct.

### Answer: (use the provided format with backticks)
```

**User message, LiveCodeBench, stdin**
```
### Question:
<PROBLEM STATEMENT, verbatim>

### Format: Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes output to STDOUT.
```python
# YOUR CODE HERE
```

### Style: Keep the solution as short and concise as possible while keeping it correct.

### Answer: (use the provided format with backticks)
```


## I2: intent: maintainable

**System message**
```
You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests.
```

**User message, HumanEval+**
```
### Question:
Complete the following Python function so that it satisfies its docstring.

```python
<FUNCTION STUB WITH DOCSTRING, verbatim>
```

### Format: Write the complete function (including the signature and any needed imports) and enclose your code within delimiters.

### Style: Write clean, readable and maintainable code that follows good software-engineering practice (for example, clear names and a simple structure).

### Answer: (use the provided format with backticks)
```

**User message, MBPP+**
```
### Question:
<PROBLEM TEXT + EXAMPLE ASSERT, verbatim>

### Format: Write a self-contained Python solution defining the function `<entry_point>` and enclose your code within delimiters.

### Style: Write clean, readable and maintainable code that follows good software-engineering practice (for example, clear names and a simple structure).

### Answer: (use the provided format with backticks)
```

**User message, LiveCodeBench, functional (starter code)**
```
### Question:
<PROBLEM STATEMENT, verbatim>

### Format: You will use the following starter code to write the solution to the problem and enclose your code within delimiters.
```python
<STARTER CODE, verbatim>
```

### Style: Write clean, readable and maintainable code that follows good software-engineering practice (for example, clear names and a simple structure).

### Answer: (use the provided format with backticks)
```

**User message, LiveCodeBench, stdin**
```
### Question:
<PROBLEM STATEMENT, verbatim>

### Format: Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, runs the algorithm and writes output to STDOUT.
```python
# YOUR CODE HERE
```

### Style: Write clean, readable and maintainable code that follows good software-engineering practice (for example, clear names and a simple structure).

### Answer: (use the provided format with backticks)
```
