import subprocess
import json

# Let's inspect all players in seq_frame_03.png (t=3.0s)
# Resolution: 1834 x 1028

# Let's list the visible players on screen at t=3.0s in Sequenza 01_1.mp4:
# 1. Ball Handler in Black Jersey (#1 or #3): (830, 720) -> Palleggiatore Trentino (Quinn Ellis)
# 2. White Jersey Defender (#4 Nico Mannion) guarding ball handler: (710, 520)
# 3. White Jersey Defender (#17 Ricci / #7 Tonut): (1230, 640)
# 4. Black Jersey Attacker (#1 Saliou Niang) near rim right: (1560, 740)
# 5. White Jersey Defender (#32 LeDay / #10 Bolmaro) on left wing: (580, 590)
# 6. Black Jersey Attacker (#2 Lamb) on left wing: (550, 630)
# 7. Black Jersey Attacker (#9 Cale) in left corner: (510, 710)
# 8. White Jersey Defender on left wing: (620, 680)
# 9. Black Jersey Attacker (#12 Mawugbe) near paint right: (1240, 560)
# 10. White Jersey Defender near rim right: (1270, 470)

print("Player video inspection script created.")
