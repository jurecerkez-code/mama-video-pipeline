@client
Feature: Clips are saved, sent, confirmed, and only then removed from the camera
  The camera is always the last copy to go. At any moment at least two verified
  copies exist before anything is deleted.

  Background:
    Given she clicked "Pošalji" on Jedan video, Serijal or Recept

  @block-5.2
  Scenario: Normal sending
    Then she sees "Ne vadi kameru i ne zatvaraj laptop." with a progress bar that keeps moving, the clip being sent, percent and minutes left
    And the clips are copied to Videos\Nutricentar on her laptop and each copy is verified by SHA 256
    And the clips are uploaded to the server
    When the server confirms every file by its hash
    Then the clips are deleted from the camera, also when the server is still busy with another video
    And she sees "Hvala ti, mama!" and hears a soft sound
    And the text says she can unplug the camera and that the video comes back into the program

  @block-5.2
  Scenario: The same clips sent once more
    Given the server already has a job made of exactly these clips
    When she sends them again
    Then no second video is made
    And the text says that their video is already there, or that it is being worked on

  @block-5.2
  Scenario: A server that does not know this laptop
    Given the laptop has no token or an old one
    When she sends her clips
    Then she reads that the clips are safe on the laptop and that she should tell Jure
    And they go by themselves once Jure has fixed it

  @block-5.2
  Scenario: One package the server refuses does not hold up the others
    Given an old package the server answers with an error
    Then the next package is sent anyway
    And the refused one is tried again every six hours
    And Jure gets one message about it

  @block-5.1
  Scenario Outline: The camera is never wiped without a server receipt
    Given sending fails because <problem>
    Then every clip is still on the camera
    And every clip is still on her laptop

    Examples:
      | problem                                     |
      | the upload was interrupted                  |
      | the server could not be reached             |
      | a hash on the server differs from the laptop |

  @block-4.3
  Scenario: The upload travels over Tailscale from another machine
    Given the server runs on one machine and the upload starts on another machine in the same tailnet
    When the clips are uploaded to the server's Tailscale name
    Then a job starts and the video arrives by mail
    And the server's upload port does not answer on its normal network address

  @block-4.1
  Scenario: The internet drops for a minute
    Given half of the clips are uploaded
    When the internet is gone for one minute and comes back
    Then the upload continues from the last chunk instead of starting over

  @block-5.2
  Scenario: No internet at all
    Given the server cannot be reached after all retries
    Then she sees "Snimke su sigurno spremljene na laptopu"
    And the camera is not wiped
    When the laptop is on again and the server can be reached
    Then the package is uploaded without anyone doing anything
    And the next time she connects the camera the confirmed clips are deleted from it

  @block-5.2
  Scenario: The laptop stays awake while sending
    Given sending is in progress and the laptop is on battery
    Then Windows does not go to sleep until she sees "Hvala ti, mama!" or the no internet screen

  @block-5.2
  Scenario: Laptop disk almost full
    Given her laptop has less free space than the clips need
    Then she sees "Laptop ima malo slobodnog mjesta"
    And nothing is copied or deleted

  @block-5.1
  Scenario: Camera unplugged during copying
    Given clips are being copied
    When she unplugs the camera
    Then she sees "Snimke nisu kopirane do kraja"
    And nothing is deleted from the camera
    And the incomplete copy is not uploaded and does not stay on the laptop
    And the next connection starts the copy again
