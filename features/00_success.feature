@success
Feature: Mom records and gets the finished video by mail
  The success criterion of the whole project, in one sentence:
  mom finishes recording, plugs the camera into her laptop, and gets the video by mail.
  Everything else in this folder is the detail behind these two scenarios.

  @manual @block-6.3
  Scenario: Mom does it alone at home (shadow mode, the video reaches Jure)
    Given mom has recorded a video with the Pocket 3
    When she connects the camera to her laptop with the USB C cable
    And she chooses file transfer on the camera screen
    And she clicks "Jedan video"
    And she pastes her script and clicks "Pošalji"
    And she waits until she sees "Hvala ti, mama!"
    And she unplugs the camera and closes the laptop
    Then Jure receives the finished video by email
    And nobody helped her at any step

  @manual @block-7.1
  Scenario: Recording to inbox with nobody in between
    Given the pipeline runs in auto mode
    And mom has recorded a video with the Pocket 3
    When she connects the camera to her laptop and chooses file transfer
    And she clicks "Jedan video"
    And she pastes her script and clicks "Pošalji"
    And she waits until she sees "Hvala ti, mama!"
    And she unplugs the camera and closes the laptop
    Then she receives an email "Tvoj video je gotov: {naslov videa}"
    And the attached video is ready to post without changes
    And Jure did nothing between her click and her email
