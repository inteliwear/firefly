"""Place panel tabs only on the two body edges parallel to the USB tongue."""
from kikit.plugin import TabsPlugin
from kikit.annotations import TabAnnotation
from kikit.common import fromMm

class BodyTabs(TabsPlugin):
    def buildTabAnnotations(self, panel):
        for s in panel.substrates:
            x0, y0, x1, y1 = s.bounds()
            x = x0 + fromMm(2.525)
            s.annotations.extend([
                TabAnnotation(None, (x, y0), (0, 1), fromMm(3.2)),
                TabAnnotation(None, (x, y1), (0, -1), fromMm(3.2)),
            ])
