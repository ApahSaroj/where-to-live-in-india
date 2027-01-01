# The interval paragraph is now authored in src/base_v35.html so that the method
# text and the runtime constants can be checked against each other by a test.
# The rewrite that used to live here would have rewritten text that no longer
# matches, so it is retired rather than silently skipped.
REWRITES3 = []
