Feature: The pipeline explains its decisions and measures itself
  These are executable checks alongside the unit tests. External providers are replaced,
  so failures here mean the logic changed, not a model or a network provider.

  @block-3.1
  Scenario: A failed stage keeps its reason
    Given an empty stage history
    When the analyze stage throws "model unavailable"
    Then the stage history records a failure named "model unavailable"

  @block-4.1
  Scenario: The same content is not a new job
    Given one uploaded package
    When the same content arrives under another package id
    Then it is marked as a duplicate of the first package

  @block-3.2
  Scenario: A deleted invented sentence passes the gate
    Given a video transcript with an invented closing thank you
    And a fix that deletes that closing thank you
    When the gate reads the captions
    Then it does not call the invented sentence a reason to hold
