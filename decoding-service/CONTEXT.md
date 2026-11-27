# Decoding

Owns the strict, stateless interpretation of a raw Pix payload into a normalized instruction. It never creates, persists, or executes a payment.

## Language

**BR Code**:
The Pix QR format defined by BACEN on top of EMV QRCPS: a flat ASCII TLV chain ending in a CRC16.
_Avoid_: QR string, EMV code

**Pix Payload**:
One raw BR Code string submitted for decoding; never logged.
_Avoid_: QR content, raw code

**Decoded Instruction**:
The normalized, validated interpretation of one Pix Payload.
_Avoid_: decoded payment, parsed QR

**Payee**:
The party that receives the funds a payload describes.
_Avoid_: recipient, beneficiary, receiver

**Pix Key**:
The DICT identifier of the Payee's account carried by a payload.
_Avoid_: chave, account key

**Key Type**:
The detected format of a Pix Key: CPF, CNPJ, phone, email, or EVP.
_Avoid_: key kind

**EVP**:
A random Pix Key: a canonical lowercase version-4 UUID.
_Avoid_: random key, UUID key

**Mode**:
Whether a payload is static (reusable, key-based) or dynamic (single-use, key- or Location-based).
_Avoid_: QR type, initiation type

**Location**:
The reference a dynamic payload carries in place of a Pix Key; echoed verbatim, never fetched.
_Avoid_: URL, payload URL

**Merchant**:
The Payee's display name and city carried by a payload.
_Avoid_: store, seller
