"""Independent single-answer questions for label replication."""
from math import ceil, factorial

CASES = {
    'badges': ('How many four-character badges can be made from the letters A through F without repetition if every badge starts with C?',5*4*3),
    'floor': ('A floor is 6 metres by 4 metres. How many 50 cm by 50 cm tiles exactly cover it without gaps or overlap?',12*8),
    'rank': ('Scores are 83, 47, 65, 81, 74, 91, 63, 82. What is the third highest score?',sorted([83,47,65,81,74,91,63,82])[-3]),
    'distance': ('Two runners start together and travel in opposite directions on a straight road at 9 and 11 kilometres per hour. How many kilometres apart are they after 90 minutes?',30),
    'water': ('A pipe fills an empty barrel in 18 minutes at a steady rate. A second pipe fills it in 36 minutes. How many minutes would they take together?',12),
    'tax': ('A shop adds 8 percent tax to the original price of 750 cents, then deducts a 25 cent voucher from the taxed price. What is the final price in cents?',750*108//100-25),
    'fold': ('A 96 cm ribbon is cut into pieces in the ratio 2:3:7. How many centimetres long is the middle-sized piece?',96*3//12),
    'remainder': ('What remainder is left when 9876 is divided by 73?',9876%73),
    'books': ('Four shelves hold 27 books each. All books are moved to new shelves that can hold 10 books each. How many new shelves are required at minimum?',ceil(4*27/10)),
    'age': ('In five years Pat will be twice as old as Lee. Lee is 14 today. How old is Pat today?',2*19-5),
    'angles': ('Two interior angles of a triangle measure 46 and 71 degrees. What is the third angle in degrees?',180-46-71),
    'lifts': ('A lift starts on floor 11, goes up 13 floors, down 8, up 5 and down 6. Which floor does it reach?',11+13-8+5-6),
    'points': ('A chess tournament awards 3 points for a win, 1 for a draw, and 0 for a loss. A team played 24 games, lost 5 and drew 7. How many points did it earn?',3*(24-5-7)+7),
    'pairs': ('A store offers 7 shirts, 5 different hats and 3 styles of shoes. How many outfits consist of exactly one of each?',7*5*3),
    'strings': ('How many distinct ways can the five distinct letters of PLANT be arranged in a row if P must appear before T?',factorial(5)//2),
    'miles': ('An odometer reads 15263 at the start of a trip and 15607 at the end. The trip used 8 gallons. What was the average number of miles per gallon?',(15607-15263)//8),
    'boxes': ('A box holds 3 red, 5 green and 8 blue marbles. In how many ways can two marbles of different colors be chosen if individual marbles are distinct and order does not matter?',3*5+3*8+5*8),
    'screen': ('An image is 1280 pixels wide and 720 high. Keeping the same aspect ratio, what is its height when scaled to a width of 640 pixels?',360),
    'twice': ('Starting at 11, repeat this operation four times: double the current number and subtract 3. What is the result?',3+(11-3)*16),
    'factor': ('How many positive divisors does 360 have, including 1 and 360?',sum(360%i==0 for i in range(1,361))),
    'minutes': ('A podcast lasts 81 minutes. At exactly 1.5 times normal speed, how many minutes does playback take?',54),
    'budget': ('A team spends 27 percent of its 900 credit allowance on transport and another 18 percent of the original allowance on food. How many credits remain?',900*55//100),
    'mean': ('The arithmetic mean of six numbers is 42. Five of them are 39, 31, 53, 48 and 36. What is the sixth number?',42*6-39-31-53-48-36),
    'benches': ('Four rows have 9 seats each. The next three rows have 11 seats each. With 17 empty seats in all, how many seats are occupied?',4*9+3*11-17),
}
