@client
Feature: The app notices the camera by itself
  Mom never starts a program. Plugging in the camera is the start.

  Background:
    Given MamaUploader started together with Windows on mom's laptop

  @block-5.2
  Scenario: Camera connected in file transfer mode
    When she connects the camera and chooses file transfer on the camera screen
    Then within 5 seconds she sees "Novi video je spreman za slanje"

  @block-5.2
  Scenario: Camera connected but the wrong option chosen on the camera
    When she connects the camera and chooses Webcam or Cancel on the camera screen
    Then after 20 seconds she sees screen E1 with a photo of the right option
    And nothing is copied or deleted

  @block-5.1
  Scenario: Camera holds only clips the server already confirmed
    Given every clip on the camera is in a package the server confirmed
    When she connects the camera and chooses file transfer
    Then those clips are deleted from the camera
    And she sees "GOTOVO"

  @block-5.1
  Scenario: Only video clips are taken
    Given the camera holds video clips and sidecar files
    When the app reads the camera
    Then only the video clips are copied and uploaded
    And sidecar files are deleted only together with their confirmed clip

  @manual @block-5.3
  Scenario: A real Pocket 3 recording
    Given the camera is set to 1080p, 9:16, 30 fps and normal colour
    And two clips were recorded talking into the camera
    When the camera is connected and file transfer is chosen
    Then the app finds both clips
    And the finished video arrives by email
