# UUIDs (Universally Unique Identifiers)
import uuid

id1 = uuid.uuid4()
id2 = uuid.uuid4()

print(id1, "\n", id2)
print(type(id1), "\n", type(id2))

id1 = str(id1)
id2 = str(id2)
print(type(id1), "\n", type(id2))
