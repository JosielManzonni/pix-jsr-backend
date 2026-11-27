# SDUI

Owns what a mobile client may show: the evaluated feature catalog and the native screen documents, plus the rules that keep a renderer from receiving content it cannot interpret safely.

## Language

### Documents

**Mobile Configuration**:
The feature catalog evaluated for one Mobile Request Context.
_Avoid_: remote config, settings

**Feature**:
A product entry point whose visibility and enablement are evaluated per request.
_Avoid_: flag, toggle, feature flag

**Screen**:
A published document that lists Components in render order.
_Avoid_: page, layout

**Component**:
A typed, declarative screen element that the Renderer maps to native code it already ships.
_Avoid_: widget, view

### Versioning

**Contract Version**:
The schema version of a configuration or screen document.
_Avoid_: API version, app version

**Revision**:
An immutable content version of one published document, independent of its Contract Version.
_Avoid_: version (unqualified)

**Compatibility Version**:
A renderer version that can safely interpret one Component representation.
_Avoid_: component version (that is the client-declared side)

### Client

**Mobile Request Context**:
The normalized client context declared through request headers; always untrusted.
_Avoid_: session, device info

**Capability**:
A stable product ability the client declares; it filters content and never authorizes anything.
_Avoid_: permission, entitlement

**Renderer**:
The native client engine that interprets SDUI documents and owns the final safe-failure decision.
_Avoid_: SDUI client, frontend
