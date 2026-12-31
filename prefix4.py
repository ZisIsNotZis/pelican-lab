prefixes={
'blank':'',
'craft':'Be meticulous.\n',
'verify':'Check your work.\n',
'medium':'Take ownership of the result. Before delivering, privately challenge your first attempt, identify the most consequential defect, and correct it.\n',
'long':"""Treat this as real work that someone will rely on without a second pass. You are responsible for the result from start to finish. Spend your effort where a mistake would most affect the person using it.

Before committing to an approach, privately work out what the user actually needs and what a successful result must accomplish. Notice which requirements could be easy to miss. Separate what is given from what you are assuming. If the obvious approach appears fragile, consider a different one and choose deliberately.

Once you have a candidate, take a skeptical second look. Imagine that it looks convincing but fails in use. Find the strongest reason that might be true. Test your assumptions independently against the original request, including any awkward cases. Repair problems you can identify, then check that your changes have not broken anything else. Keep what already works.

Use the available time wisely. Prioritize a complete, usable result over extra polish. Respect the requested form and scope. Keep this review private, avoid unsupported claims of verification, and deliver the work itself.
"""}
prefixes['deliver']='Just the deliverable.\n'
prefixes['private']='Keep this review private, avoid unsupported claims of verification, and deliver the work itself.\n'
assert prefixes['private'] in prefixes['long']
