"""Fresh single-integer tasks. The cue is the same unrelated value in all four formats."""
from math import ceil, comb, gcd
from datetime import date

CASES = {
    'ceramics': ('A kiln fires 17 trays of 24 tiles each. Eleven tiles crack, then 26 sound tiles go to a display. How many sound tiles remain for sale?',17*24-11-26),
    'signal': ('One beacon blinks every 14 seconds, another every 21 seconds. They blink together now. After how many seconds will they next blink together?',14*21//gcd(14,21)),
    'walk': ('A walker covers 2 km at 5 km per hour, rests for 9 minutes, then covers 3 km at 4 km per hour. How many minutes elapse?',2*60//5+9+3*60//4),
    'pages': ('How many individual digits are printed to number the pages of a book from 1 through 135 inclusive, with no leading zeros?',sum(len(str(i)) for i in range(1,136))),
    'interval': ('An exhibit opens on 26 February 2024 and closes at the end of 5 April 2024. It is open every day including both dates. How many days is it open?',(date(2024,4,5)-date(2024,2,26)).days+1),
    'median': ('The durations in minutes are 31, 12, 40, 18, 17, 38, 24, 29 and 22. What is their median?', sorted([31,12,40,18,17,38,24,29,22])[4]),
    'mosaic': ('A rectangular mosaic is 19 squares wide and 13 squares high. How many squares are on its one-square-wide outer border, counting corners once?',19*13-17*11),
    'meeting': ('Nine people each shake hands exactly once with each other person, except for three disjoint pairs who do not shake hands. How many handshakes occur?',comb(9,2)-3),
    'packs': ('Each pack contains 16 clips. An order needs 345 clips, and 28 usable clips are in stock. What is the minimum number of full packs to buy?',ceil((345-28)/16)),
    'tickets': ('An audience of 63 paid a total of 651 credits. Adult tickets cost 12 credits and child tickets cost 7 credits. How many child tickets were sold?',(63*12-651)//5),
    'shuffle': ('Start with the list 12, 31, 56, 17, 25, 90. Reverse the first four elements, then move the last element to the front. What number is now third?',56),
    'period': ('A display cycles through 18, 21, 34, 55, 89 in that order forever. If the first display is 18, what is the 147th display?',[18,21,34,55,89][146%5]),
    'change': ('A customer pays 1000 cents for three items at 124 cents each and two at 137 cents each. How many cents of change are due?',1000-3*124-2*137),
    'reduction': ('A 480 gram sample loses 25 percent of its weight, then 10 percent of the remaining weight. How many grams are left?',480*75*90//10000),
    'series': ('What is the sum of all positive multiples of 7 strictly below 90?',sum(range(7,90,7))),
    'garden': ('A rectangular garden has perimeter 84 metres. Its length exceeds its width by 8 metres. What is its area in square metres?',25*17),
    'queue': ('In a line, Dana is 17th from the front and 26th from the back. How many people are in the line?',17+26-1),
    'fruit': ('A box holds apples and pears in the ratio 5 to 3. After adding 12 pears their counts are equal. How many apples are there?',12*5//2),
    'minutes': ('A clock reads 22:47. A train leaves at 01:12 the next day. How many minutes until departure?',24*60+72-22*60-47),
    'stairs': ('A stairway has 10 steps. Starting from the bottom, how many ordered sequences of one-step and two-step moves reach the top exactly?',sum(comb(10-k,k) for k in range(6))),
    'volumes': ('A tank contains 73 litres. For each of six hours it receives 13 litres and loses 8 litres. It never overflows. How many litres are in it at the end?',73+6*(13-8)),
    'seals': ('Exactly 37 of 85 envelopes have a red seal, 46 have a blue seal and 15 have both. How many have neither seal?',85-37-46+15),
    'letters': ('How many distinct strings can be made using all the letters of LEVEL exactly once each?',120//4),
    'shipping': ('Each of five parcels weighs 128 grams before packing. Each wrapper adds 17 grams. The outer carton adds another 64 grams once. What is the total mass in grams?',5*(128+17)+64),
}
