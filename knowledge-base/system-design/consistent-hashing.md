# Consistent Hashing

A technique for distributing load across nodes such that only **K/N keys need remapping** when a node is added or removed (compared to K remappings with naive modulo hashing).

## How it works

Nodes and keys are placed on a virtual ring using a hash function. Each key is assigned to the first node clockwise from its position on the ring.

```
hash(key) % 2^32  →  position on ring
```

## Virtual nodes

Each physical node maps to multiple positions on the ring to improve distribution uniformity and handle heterogeneous hardware. A powerful node can own more virtual nodes than a weaker one.

## Where it's used

- **Amazon Dynamo** — original popularizer; each node has 100-200 virtual nodes
- **Apache Cassandra** — uses consistent hashing for partition key routing
- **CDN routing** — assigns content to cache servers
- **Chord protocol** — O(log N) lookups using finger tables

## Trade-offs

**Pros:** Minimal remapping on node changes, easy horizontal scaling  
**Cons:** Non-uniform load without virtual nodes, added complexity vs. simple sharding

## Related topics

- CAP theorem (consistency vs. availability during partition)
- Replication strategies (how many nodes store each key)
