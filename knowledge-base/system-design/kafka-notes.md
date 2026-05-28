# Apache Kafka

A distributed event streaming platform designed for high-throughput, fault-tolerant, real-time data pipelines.

## Core concepts

**Topic** — a named, ordered, immutable log of records. Topics are split into partitions for parallelism.

**Partition** — the unit of parallelism and ordering. Records within a partition are totally ordered by offset; across partitions they are not.

**Producer** — appends records to a topic. Partition assignment: round-robin by default, or by key hash for ordered delivery.

**Consumer** — reads records by offset. Kafka never pushes; consumers pull and track their own offset.

**Consumer group** — multiple consumers sharing a group ID. Each partition is assigned to exactly one consumer in the group, enabling parallel consumption. Adding consumers up to the partition count increases throughput.

## Replication

Each partition has one leader and N-1 followers (replicas). Producers/consumers talk only to the leader. Followers replicate asynchronously. `acks=all` + `min.insync.replicas=2` gives strong durability.

## Key guarantees

- At-least-once delivery by default
- Exactly-once semantics (EOS) available via idempotent producers + transactions
- Records are retained by time or size (not by consumer ACK)

## Kafka vs RabbitMQ

| | Kafka | RabbitMQ |
|---|---|---|
| Model | Pull, log-based | Push, queue-based |
| Retention | Time/size-based | Deleted after ACK |
| Replay | Yes (seek by offset) | No |
| Throughput | Very high | Moderate |
| Use case | Event streaming, audit log | Task queues, RPC |

## When to use Kafka

- Event sourcing / audit log
- Fan-out to multiple consumers
- High-throughput ingestion (metrics, clickstream)
- Stream processing pipelines (Kafka Streams, Flink)
