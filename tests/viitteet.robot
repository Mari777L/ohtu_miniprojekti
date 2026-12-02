*** Settings ***
Library           SeleniumLibrary
Suite Setup       Open Browser    http://localhost:5000    headlesschrome
Suite Teardown    Close All Browsers

*** Test Cases ***
Etusivu latautuu
    Go To    http://localhost:5000
    Page Should Contain    Viitteiden hallinta
    Page Should Contain Element    name=citation_key

Uuden viitteen lisaaminen onnistuu
    Go To    http://localhost:5000
    Input Text    name=citation_key    Martin2008
    Input Text    name=author          Robert C. Martin
    Input Text    name=title           Clean Code
    Input Text    name=year            2008
    Select From List By Label    name=type    Kirja
    Click Button    Lisää viite
    Wait Until Page Contains    viite lisätty   timeout=3s

Lisatty viite nakyy viitelistalla
    Go To    http://localhost:5000
    Click Link    Näytä viitelista
    Page Should Contain    Martin2008
    Page Should Contain    Clean Code

Tyhja kentta estaa viitteen tallennuksen
    Go To    http://localhost:5000
    Input Text    name=citation_key    Martin2008
    Input Text    name=title           Clean Code
    Input Text    name=year            2026
    Select From List By Label    name=type    Kirja
    Click Button    Lisää viite
    Wait Until Page Contains    Kaikki kentät on täytettävä!    timeout=3s
