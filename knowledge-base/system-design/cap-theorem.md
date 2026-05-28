# CAP Theorem

States that a distributed system can guarantee at most **two of three** properties simultaneously:

- **C**onsistency — every read receives the most recent write or an error
- **A**vailability — every request receives a (non-error) response
- **P**artition tolerance — system continues despite network partitions

Since network partitions are unavoidable in practice, the real choice is between **CP** and **AP**.

## CP systems (consistency over availability)

When a partition occurs, CP systems reject requests that could return stale data.

Examples: HBase, ZooKeeper, etcd

## AP systems (availability over consistency)

When a partition occurs, AP systems return potentially stale data rather than failing.

Examples: DynamoDB (with eventual consistency), CouchDB, Cassandra (configurable)

## PACELC extension

PACELC improves on CAP by also considering the latency vs. consistency trade-off when the network is *not* partitioned:

```
If Partition → (Availability vs. Consistency)
Else         → (Latency vs. Consistency)
```

## Practical notes

- "Consistency" in CAP means linearizability, not the C in ACID
- Most modern systems expose tunable consistency (quorum reads/writes)
- Dynamo: R + W > N guarantees strong consistency (R=read replicas, W=write replicas, N=total)
