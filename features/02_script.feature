@client
Feature: Mom adds her script, or sends without one
  The script tells the editor the topic, the title she wants and her wishes.
  It is optional.

  Background:
    Given the camera is connected in file transfer mode
    And she sees "Novi video je spreman za slanje"

  @block-5.2
  Scenario: With a script
    When she pastes her script into the text field
    And she clicks "Pošalji"
    Then the package contains her script as skripta.txt
    And sending starts

  @block-5.2
  Scenario: Without a script
    When she clicks "Pošalji bez skripte"
    Then the package contains an empty script
    And sending starts

  @block-5.2
  Scenario: She closes the window without choosing
    When she closes the window
    Then nothing is sent and nothing is deleted from the camera
    And the next time she connects the camera she is asked again

  @block-5.2
  Scenario: Several videos recorded before plugging in (decision D1, default)
    Given the camera holds clips with gaps of more than 20 minutes between recordings
    When the app reads the camera
    Then she sees one group per recording session, each with a thumbnail and its own script field
    And after she clicks "Pošalji sve" every group becomes its own job on the server
