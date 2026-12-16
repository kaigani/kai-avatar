from features import *
import sys
head()
eyes()
mouth()
ears()
bust()
from finish import blendneck, occlusion, posture
if '--bare' not in sys.argv:
 from groom import hair
 hair()
posture()
blendneck()
if '--quick' not in sys.argv: occlusion()
write('cache/candidate.glb' if '--test' in sys.argv else '../Avatar/Kai.glb')
