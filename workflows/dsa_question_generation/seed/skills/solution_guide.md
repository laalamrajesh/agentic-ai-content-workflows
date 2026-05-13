# Solution Writing Guide — DSA Question Generation

## Code Standards
- Use Python 3.10+ features where appropriate
- Import only from standard library unless specified
- Handle all edge cases: empty input, single element, maximum constraints

## solve() Function Contract
- Read from sys.stdin (not input() for large inputs)
- Write to sys.stdout
- No global state between test cases

## Common Patterns
- Two pointers: use `left`, `right` variable names
- Sliding window: use `window_start`, `window_end`  
- DP: clearly name state variables and transitions
- Graph: use adjacency list format

## Complexity Requirements
- State time complexity in Big-O
- State space complexity separately (exclude input)
- Justify why the solution meets the constraints

## Testing
- The solution will be validated against the test case script
- Ensure solve() handles the exact input format in the problem
