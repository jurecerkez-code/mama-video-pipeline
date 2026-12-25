@client
Feature: The app notices the camera by itself
  Mom never starts a program. Plugging in the camera is the start.

  Background:
    Given MamaUploader started together with Windows on mom's laptop

  @block-5.2
  Scenario: Camera connected in file transfer mode
    When she connects the camera and chooses file transfer on the camera screen
    Then within 5 seconds the window opens with the greeting for the time of day and the question of the day
    And she sees "Jedan video", "Serijal" and "Recept"

  @block-5.2
  Scenario Outline: The greeting follows the laptop clock
    Given the laptop clock shows <time>
    When the window opens
    Then the title is "<greeting>, mama"

    Examples:
      | time  | greeting    |
      | 08:30 | Dobro jutro |
      | 14:00 | Bok         |
      | 21:15 | Dobra večer |

  @block-5.2
  Scenario: The question changes once a day
    Given the window opened twice on the same day
    Then both times the question under the title is the same
    And on the next day it is the next question from UX_COPY_HR E2

  @block-5.2
  Scenario: Camera connected but the wrong option chosen on the camera
    When she connects the camera and chooses Webcam or Cancel on the camera screen
    Then after 20 seconds she sees screen E1 with a drawing of what to tap
    And nothing is copied or deleted
    And the screen goes away by itself when the clips appear or she pulls the cable
    And it does not come back until the camera is connected again

  @block-5.2 @client
  Scenario: The window comes back when she only put it away
    Given she minimised the window to the taskbar
    When she clicks the icon, connects the camera, or a video is finished
    Then the window is in front of her again

  @block-5.1
  Scenario: Camera holds only clips the server already confirmed
    Given every clip on the camera is in a package the server confirmed
    When she connects the camera and chooses file transfer
    Then those clips are deleted from the camera
    And she sees "Hvala ti, mama!"

  @block-5.1
  Scenario: Only video clips are taken
    Given the camera holds video clips and sidecar files
    When the app reads the camera
    Then only the video clips are copied and uploaded
    And sidecar files are deleted only together with their confirmed clip

  @block-5.1
  Scenario: Names changed in the camera's own menu
    Given somebody gave the folders and files of the camera a name of their own in "Naming Management"
    When she connects the camera and chooses file transfer
    Then the app finds the clips all the same

  @manual @block-5.3
  Scenario: A real Pocket 3 recording
    Given the camera is set to 1080p, 9:16, 30 fps and normal colour
    And two clips were recorded talking into the camera
    When the camera is connected and file transfer is chosen
    Then the app finds both clips
    And the finished video arrives by email

  @block-5.1
  Scenario: Only the Pocket 3 counts, on its cable or as a card in a reader
    When a removable drive appears
    Then the app takes it only when its folders and file names are the Pocket 3's
    And the camera's microSD card in a card reader works the same as the camera on its cable
    And other USB sticks, phones and cameras are ignored

