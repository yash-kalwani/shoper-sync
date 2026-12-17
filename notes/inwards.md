### Notes

- the entire process is extremely manual
- entire thing can be automated
- requires 3 steps
- - first is inward in jockey customisation via ptffiles or whatever
- - then add the invoice number 
- - then come back to shoper then bunch of things here, round off error thing
- - then go back to jockey customisation, then do bulk migration, then click on proceed or whatever
- then the entire thing is done


- here the only manual thing is the round off bit
- the tab tab thing will be difficult to figure out but can be done
- some mapping is required here, the bill was form odisa so a 2000 company was used




Steps


1. Customizations, Jockey customizations
2. Jockey customizations, PTfiles ( third option in the list )
3. Add all the invoice numbers in the input text box with comma-separated values
4. click Download, wait shit ton of time
4. click ok once download, if not then crash 
5. close the window


in shoper now

1. Stock in the toolbar, goods inwards
1. Transaction type: purchase
2. Reason code: F2, others
3. Supplier ID: F2, pick one
4. Tab and go to ref/dc number. This takes a lot of time here is where the above ptfiles are imported
4.1 this basically gets all the invoices loaded prev and shows its data. This needs to be done indv
4.2 select one invoice, click ok
4.3 then tab tab x N
5. verify the amount in the bottom right and fix the round off issue
6. click okay
7. can confirm that the note has the round off value in it so if that value if more than 1 rs then press no, otherwise press yes
8. ok again bottom right
9. ok again in a new modal 
10. goods inwards - wish to print audit trail - No

now back to jockey customisation

1. click on Jockey customization, from the drop-down, click on Batch Migration.
2. In the new modal, there will be an update button. Click on it.
2.1 modal does not close on its own. We need to close it.


## Script inwards

date - 16 Dec 2026
notes - 4 bills here, dont have the bill number here. Praivn and my script did it together

date - 17 Dec 2026
bill number - 2603561281
notes - amt was 252438 and my script rounded it down since the value in shoper was less than .5 but in physical bill was more than .5 need to adjust against tally