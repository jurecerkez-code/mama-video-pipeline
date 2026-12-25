@ops
Feature: Set up once, then it runs by itself
  After installation nobody has to start, restart or renew anything.

  @manual @block-6.2
  Scenario: The server restarts
    When the server reboots and nobody logs in
    Then the inbox and the worker are running again within 2 minutes
    And a package uploaded afterwards is edited and mailed

  @block-3.4
  Scenario: The worker crashes
    When the worker process dies
    Then it is restarted automatically
    And the job it was working on continues

  @manual @block-6.2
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
    Given a raw package finished more than 7 days ago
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
    Given Jure pushed the tag client-v0.3.0 and GitHub built MamaUploader.exe for that release
    When the server's daily maintenance has run mamactl client sync
    And mom's app is idle, with no window open and nothing being sent
    Then within the hour the app downloads the new version over Tailscale and checks its hash
    And it restarts as the new version, without anyone at her laptop
    But if the new version does not start, the previous version runs instead and the report says so

  @block-5.4
  Scenario: An update never interrupts her
    Given mom is choosing what to send or her clips are being sent
    When a new version is available
    Then the app waits until it is idle again before it restarts

  @block-5.4
  Scenario: Jure sees that mom's laptop is fine
    Given mom's app reports to the server at start and every hour
    Then mamactl devices shows its version, pending packages and free disk space
    And when her laptop has not reported for 7 days Jure gets a Telegram notice

  @block-6.1
  Scenario: A fresh Ubuntu becomes the server with one prompt
    Given a fresh Ubuntu 24.04 in GitHub Actions
    When bootstrap.sh runs in its ci mode
    Then everything is installed and configured without a question
    And pytest and mamactl e2e pass
    And running bootstrap.sh a second time changes nothing and passes again

  @manual @block-6.2
  Scenario: The server host runs on its own
    Given the server host is set up with bootstrap.sh and tagged video-server
    When it reboots with the lid closed
    Then mamactl e2e passes without anyone starting anything
    And on an old laptop the battery charge is limited, or the report says it cannot be

  @block-3.1 @block-5.1
  Scenario: Each module can be tested without the ones after it
    Given stand ins for the camera, Tailscale, Gmail, Nebius and Hermes (tests/e2e)
    When a package is uploaded
    Then the job finishes within minutes without a model and without a password
    And no mail leaves the computer it runs on

  @manual @block-6.2
  Scenario: The server laptop sets itself up from the USB stick
    Given an empty laptop, the USB stick from Berlin and a network cable
    When Jure confirms the disk wipe and types his name, user and password
    And he double clicks novi_server.cmd on his Windows laptop, types the address and logs in to Tailscale
    Then everything else is installed without a question
    And mamactl check says the server is ready, and says it again after a reboot with the lid closed

  @block-6.2 @ops
  Scenario: A new server takes the place of a broken one
    Given the newest "kopija servera" from the Sunday mail lies in Jure's Downloads folder
    When he sets up a new computer with novi_server.cmd and answers DA to bringing the copy back
    Then the new server knows mom's laptop and everything the old one learned
    And nothing has to be done on mom's laptop
