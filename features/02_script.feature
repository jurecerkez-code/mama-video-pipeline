@client
Feature: Mom says what she sends: one video, a series, or a recipe
  One recording session, one camera connection, one kind (decision D1).
  The script is always optional: without it Hermes works from what she says.

  Background:
    Given the camera is connected in file transfer mode
    And she sees "Novi video je spreman za slanje"

  @block-5.2
  Scenario: One video with a script
    When she clicks "Jedan video"
    And she pastes her script into the text field
    And she clicks "Pošalji"
    Then the package is of kind single and contains her script
    And sending starts

  @block-5.2
  Scenario: One video without a script
    When she clicks "Jedan video"
    And she clicks "Pošalji bez skripte"
    Then the package is of kind single with an empty script
    And sending starts

  @block-5.2
  Scenario: A series
    When she clicks "Serijal"
    And she types the series name "Probava" and chooses 4 parts
    And she pastes scripts for some of the parts and leaves the others empty
    And she clicks "Pošalji serijal"
    Then the package is of kind series with the name, 4 parts and the scripts she gave
    And sending starts

  @block-5.2
  Scenario: A recipe
    When she clicks "Recept"
    And she types the recipe name "Leća s povrćem"
    And she clicks "Pošalji recept"
    Then the package is of kind recipe with the name and the recipe text if she gave one
    And sending starts

  @block-5.2
  Scenario: She changes her mind
    When she clicks "Serijal"
    And she clicks "Natrag"
    Then she sees "Novi video je spreman za slanje" again and nothing was sent

  @block-5.2
  Scenario: She closes the window without choosing
    When she closes the window
    Then nothing is sent and nothing is deleted from the camera
    And the next time she connects the camera she is asked again

  @block-2.3
  Scenario: A series without scripts
    Given a series package with 4 parts and no scripts
    When Hermes edits it
    Then Hermes assigns the clips to 4 parts by what she says in each
    And every part is its own video labelled with the series name and "1/4" to "4/4"

  @block-2.3
  Scenario: A series with scripts
    Given a series package with a script for every part
    When Hermes edits it
    Then every part follows its own script, in the order of the scripts

  @block-2.3
  Scenario: A recipe
    Given a recipe package with a talking intro, overhead steps and a closing
    When Hermes edits it
    Then the video starts with the smiling intro, shows the steps in order and ends with her closing words
    And slow wordless parts are sped up and amounts appear as notes

  @block-3.3
  Scenario: A finished series arrives as one mail per part
    Given the series "Probava" with 4 parts passed the gate
    Then 4 emails are sent, each with one part attached
    And the subject of the mail is "Serijal {ime serijala}: dio {n} od {N} je gotov" with the name and the part filled in
