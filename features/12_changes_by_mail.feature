Feature: Mom asks for changes by replying to the mail
  She answers the mail that brought the video in her own words; a new version comes back (decision D19).

  @block-7.2 @server
  Scenario: A reply with two changes brings back a new version
    Given mom received version v1 of a video by mail
    When she replies asking for a new title and one sentence less
    Then she gets a short confirmation of what will change
    And Jure gets a Telegram copy
    And version v2 reaches her with only those two things different

  @block-7.2 @server
  Scenario: Only her replies to a video mail are read
    Given a mail in the pipeline inbox from another address
    And a mail from mom that does not answer a video mail
    When the inbox is read
    Then neither starts a change

  @block-7.2 @server
  Scenario: An unclear request gets a question, not a guess
    Given mom replies with a change that matches nothing in the transcript
    When the reply is read
    Then she gets one short question back
    And no new version is made

  @block-7.2 @server
  Scenario: Limits keep it safe
    Given three changes to the same video today
    When a fourth reply arrives
    Then no new version is made and Jure is told
