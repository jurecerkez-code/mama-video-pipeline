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
    Then the clips are deleted from the camera
    And she sees "Hvala ti, mama!" and hears a soft sound
    And the text says she can unplug the camera, close the laptop, and that the video will come by mail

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
    Then nothing is deleted anywhere
    And the incomplete copy is not uploaded
    And the next connection starts the copy again
