// Keep this object valid JSON. The offline CLI reads it without executing JavaScript.
// Names and notes are ordered Chinese, English, Japanese.
const EXTENSIONS = {
  "cam/kenBurns": {
    "names": ["缓移变焦", "Ken Burns pan and zoom", "ケン・バーンズ効果"],
    "tags": ["calm", "emotional"],
    "notes": ["从全景缓缓推向画面右上方，起步和收尾放慢，适合把视线从风景引向远处的主体", "Ease from the full frame toward a subject in the upper right, slowing at both ends", "全景から右上の被写体へゆっくり寄り、動き始めと終わりを滑らかにする"]
  },
  "fx/tiltShift": {
    "names": ["移轴虚化", "Tilt-shift blur", "チルトシフトぼかし"],
    "tags": ["calm", "graphic"],
    "notes": ["保留画面中部的水平清晰带，向上下边缘逐渐加深虚化，适合俯拍街景或山谷", "Keep a horizontal strip in focus and gradually soften the foreground and distance for a miniature look", "中央の横帯にピントを残し、上下へ徐々にぼかして街や谷をミニチュアのように見せる"]
  },
  "trans/crossDissolve": {
    "names": ["交叉叠化", "Cross dissolve", "クロスディゾルブ"],
    "tags": ["calm", "emotional"],
    "notes": ["前一镜尾帧逐渐淡出，后一镜同步显现，适合衔接同一地点的不同时刻", "Fade the outgoing frame into the incoming shot to suggest time passing in one place", "前のカットの最終フレームに次の映像を重ね、同じ場所での時間の経過を表す"]
  },
  "trans/dipToBlack": {
    "names": ["淡至黑场", "Dip to black", "黒ディップ"],
    "tags": ["calm", "editorial"],
    "notes": ["前一镜淡至全黑，再从黑场引出下一镜，适合分隔章节", "Fade through black to separate chapters with a moment of visual rest", "前の映像を黒に落とし、暗転から次の場面を浮かび上がらせて章を区切る"]
  },
  "trans/dipToWhite": {
    "names": ["淡至白场", "Dip to white", "白ディップ"],
    "tags": ["pop", "emotional"],
    "notes": ["让亮度升至纯白再显出下一镜，适合从逆光切入回忆", "Wash the image to white before revealing the next shot, as when entering a memory from a backlit scene", "逆光から回想へ移るように、画面を白く染めてから次の映像を見せる"]
  }
};

(() => {
  function extend(id, definition) {
    const [group, key] = id.split('/');
    const {names, tags, notes} = EXTENSIONS[id];
    if (J.registry(group)[key]) throw Error('Duplicate technique: ' + id);
    J.register(group, key, {name: names[2], tags, extra: true, ...definition}, 'video-cut');
    if (typeof LABELS === 'undefined') return; // Headless export needs only the renderer.
    if (typeof DATA !== 'undefined') DATA.groups.find(g => g.id === group).items.push({
      key, name: names[2], zh: names[0], tags, badges: [], src: null, ae: null, desc: ''
    });
    LABELS[group][key] = names.slice(0, 2);
    NOTES[group][key] = notes;
  }

  extend('cam/kenBurns', {
    get({lt, cut, W, H}) {
      const t = J.clamp(lt / cut.dur);
      const zoom = 0.2 * t * t * (3 - 2 * t);
      // Keep the pivot at (76%, 30%) fixed while zooming, without exposing an edge.
      return {s: 1 + zoom, x: -0.26 * W * zoom, y: 0.2 * H * zoom};
    }
  });

  extend('fx/tiltShift', {
    scratch: true, wholeShot: true, dur: 24,
    draw(ctx, event, progress, {cw, ch, S, tmp}) {
      const layer = tmp(cw, ch);
      const blur = layer.getContext('2d');
      blur.save();
      blur.clearRect(0, 0, cw, ch);
      blur.filter = 'blur(' + Math.max(2, ch * 0.025) + 'px)';
      blur.drawImage(S, 0, 0);
      blur.filter = 'none';
      const mask = blur.createLinearGradient(0, 0, 0, ch);
      mask.addColorStop(0.14, 'black');
      mask.addColorStop(0.40, 'transparent');
      mask.addColorStop(0.55, 'transparent');
      mask.addColorStop(0.86, 'black');
      blur.globalCompositeOperation = 'destination-in';
      blur.fillStyle = mask;
      blur.fillRect(0, 0, cw, ch);
      blur.restore();
      ctx.save();
      // Only the comparison preview fades between clean and processed frames.
      if (event.demo) ctx.globalAlpha = Math.min(1, progress * 4, (1 - progress) * 4);
      ctx.drawImage(layer, 0, 0);
      ctx.restore();
    }
  });

  extend('trans/crossDissolve', {
    dur: 0.6,
    draw(ctx, a, b, progress) {
      ctx.save();
      ctx.drawImage(a, 0, 0);
      ctx.globalAlpha = progress;
      ctx.drawImage(b, 0, 0);
      ctx.restore();
    }
  });

  function dip(color) {
    return {
      dur: 0.6,
      draw(ctx, a, b, progress, {cw, ch}) {
        ctx.save();
        ctx.fillStyle = color;
        ctx.fillRect(0, 0, cw, ch);
        ctx.globalAlpha = Math.abs(2 * progress - 1);
        ctx.drawImage(progress < 0.5 ? a : b, 0, 0);
        ctx.restore();
      }
    };
  }

  extend('trans/dipToBlack', dip('#000'));
  extend('trans/dipToWhite', dip('#fff'));
})();
