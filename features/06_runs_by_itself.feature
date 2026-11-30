@ops
Feature: Set up once, then it runs by itself
  After installation nobody has to start, restart or renew anything.

  @block-3.4
  Scenario: The server restarts
    When the server reboots and nobody logs in
    Then the inbox and the worker are running again within 2 minutes
    And a package uploaded afterwards is edited and mailed

  @block-3.4
  Scenario: The worker crashes
    When the worker process dies
    Then it is restarted automatically
    And the job it was working on continues

  @block-3.4
  Scenario: The server is down
    When the server is unreachable for more than 15 minutes
    Then Jure receives an alarm email
    And mom's clips wait safely on her laptop and on the camera

  @block-4.2
  Scenario: The weekly self test finds a problem before mom does
    Given it is Sunday 06:00
    Then golden video 1 is uploaded through the inbox as device selftest
    And Hermes edits it and the gate checks it
    And Jure gets a Telegram message saying pass or fail with the time of every stage
    And mom never receives a self test video

  @block-3.4
  Scenario: Old uploads are cleaned up
    Given a raw package finished more than 30 days ago
    Then it is deleted from the server
    And its finished video is kept

  @block-5.2
  Scenario: Mom's laptop restarts
    When mom's laptop restarts
    Then MamaUploader is running before she connects the camera

  @manual @block-6.3
  Scenario: Half a year later
    Given 6 months passed since installation
    Then mom's laptop still reaches the server without anyone logging in to Tailscale again

  @block-5.4
  Scenario: A bug in mom's app is fixed from Berlin
    Given a new MamaUploader version was published on the server
    When mom's laptop starts
    Then the app downloads the new version over Tailscale and checks its hash
    And the new version runs from the next start, without anyone at her laptop
    But if the new version does not start, the previous version runs instead

  @block-5.4
  Scenario: Jure sees that mom's laptop is fine
    Given mom's app reports to the server at start and every hour
    Then mamactl devices shows its version, pending packages and free disk space
    And when her laptop has not reported for 7 days Jure gets a Telegram notice

  @block-6.1
  Scenario: A fresh Ubuntu becomes the server with one prompt
    Given a fresh Ubuntu 24.04 with git, gh, the repository and Hermes
    When Hermes follows the handover prompt
    Then bootstrap.sh installs and configures everything, asking Jure only for the secrets
    And the report ends with mamactl e2e PASS
    And running the handover a second time changes nothing and passes again

  @manual @block-6.2
  Scenario: The server host runs on its own
    Given the server host is set up with bootstrap.sh and tagged video-server
    When it reboots with the lid closed
    Then mamactl e2e passes without anyone starting anything
    And on an old laptop the battery charge is limited, or the report says it cannot be
