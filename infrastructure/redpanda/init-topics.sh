#!/bin/sh
set -eu

BOOTSTRAP="${KAFKA_BOOTSTRAP_SERVERS:-redpanda:9092}"

topics="
mailbox.connection.changed
mail.message.ingested
mail.message.updated
mail.message.deleted
mail.draft.send
mail.draft.send.dlq
context.facts.proposed
"

for topic in $topics; do
  rpk topic create "$topic" --brokers "$BOOTSTRAP" -p 1 -r 1 || true
done

echo "Kafka topics ensured"