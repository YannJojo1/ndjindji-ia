cd /tmp/claude-0/s/606774537981/scratchpad
echo "10 22 21 16 08 15 06 18 07 12 13 02 03 09 04 20 14 19 05 17f 17c 17d 17a 17b 17e 01" | tr ' ' '\n' | xargs -P4 -I{} sh -c 'python3 an_m.py {} 30 4 > lg_{}.txt 2>&1; echo {} $? >> done.txt'
