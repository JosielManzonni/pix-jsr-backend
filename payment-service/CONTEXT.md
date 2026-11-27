# Payment

Owns the Payment lifecycle: idempotent creation from normalized data, asynchronous execution through an Executor, and owner-scoped retrieval and history. It never parses a Pix Payload and performs no DICT operations.

## Language

### Parties

**User**:
The person (CPF or CNPJ) that an API key identifies.
_Avoid_: caller, payer, client, customer

**Owner**:
The User a Payment belongs to; every read is scoped to the Owner.
_Avoid_: caller, creator

**Payee**:
The party that receives the funds of a Payment, identified by its Pix Key.
_Avoid_: recipient, beneficiary, receiver

### Lifecycle

**Payment**:
The aggregate that records one transfer request and is the only authority over its status.
_Avoid_: transaction, transfer, order

**Terminal State**:
A Payment status that never changes again: `confirmed` or `failed`.
_Avoid_: final status, closed

**Payment Intent**:
The queued unit of execution work created atomically with its Payment.
_Avoid_: job, task, message

**Claim**:
The atomic, single-winner acquisition of a pending Payment Intent by one consumer.
_Avoid_: lock, lease (unqualified)

**Claim Lease**:
The bounded time a Claim stays valid; when it expires before finalization, the Payment fails.
_Avoid_: timeout (that is the Executor call limit), lock TTL

**Executor**:
The port that moves money for a claimed Payment Intent and reports confirmation or failure.
_Avoid_: bank client, processor, gateway

**Pedro Bank**:
The in-repository fake Executor: deterministic confirmation, injectable failure, no network.
_Avoid_: mock bank, stub

### Idempotency

**Idempotency Key**:
A client-chosen value that, scoped to its Owner, makes one creation request repeatable.
_Avoid_: request ID, dedup key

**Request Fingerprint**:
The canonical digest of a creation request body, used to tell a replay from a conflicting reuse.
_Avoid_: hash, checksum

### Reading

**Payment History**:
The Owner's Payments, newest first, read page by page through an opaque cursor.
_Avoid_: statement, ledger, transaction list
