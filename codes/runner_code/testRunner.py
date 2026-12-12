from Runner import Runner

runner = Runner("TestRunner")

runner.run_manylines(
"""
a = 'aa'
print(a)

"""
)
