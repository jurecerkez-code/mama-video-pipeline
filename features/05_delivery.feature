@server
Feature: The finished video arrives by mail

  @block-7.1
  Scenario: Auto mode sends to mom
    Given the pipeline runs in auto mode
    When a job passes all checks
    Then mom receives an email "Tvoj video je gotov: {naslov videa}" with the video attached
    And the attachment is at most 25 MB
    And Jure gets a Telegram message that it is done

  @block-3.3
  Scenario: Shadow mode sends to Jure only
    Given the pipeline runs in shadow mode
    When a job passes all checks
    Then Jure receives the email with the video attached
    And mom receives nothing

  @block-3.3
  Scenario: Fast enough
    Given the upload of up to 3 minutes of footage finished
    Then the email is sent within 45 minutes

  @block-3.3
  Scenario: The mail account stops working
    Given Gmail rejects the app password
    Then the job is held with reason smtp_auth
    And Jure gets a Telegram message
    And after a new app password the video can be sent again with one command
