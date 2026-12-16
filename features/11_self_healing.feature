Feature: The server heals and cleans itself
  The server laptop at mom's runs for weeks without Jure (decision D20).

  @block-3.5 @server
  Scenario: Leftovers are cleaned before the disk fills up
    Given render layers of a job done 8 days ago and raw clips of a job done 8 days ago
    When the daily maintenance runs
    Then both are deleted and the finals and versions stay

  @block-3.5 @server
  Scenario: A nearly full disk is cleaned at once and stops new uploads only as a last resort
    Given less than 15 percent of the disk is free
    When the disk guard runs
    Then it cleans the render layers at once and sends Jure a Telegram
    And below 5 GB the inbox answers 507 and the app waits

  @block-3.5 @server
  Scenario: A broken update rolls itself back
    Given a new server tag whose self test fails
    When the nightly update runs
    Then the server goes back to the previous tag
    And Jure gets a Telegram with the failing stage

  @block-3.5 @server
  Scenario: A correction still works while its link is alive
    Given a video done 8 days ago whose raw clips are gone
    When mom opens the link in the mail and asks for a change
    Then the new version is made from the joined recording that is kept for 30 days

  @block-3.5 @server
  Scenario: A silent server is noticed
    Given the worker has stopped pinging Healthchecks for 15 minutes
    Then Healthchecks mails Jure
