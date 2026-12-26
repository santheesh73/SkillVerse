"use client";

import { useEffect, useRef } from "react";

export function OrbitField() {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext("2d");
    if (!element || !context) return;

    function draw() {
      if (!element || !context) return;
      const { width, height } = element.getBoundingClientRect();
      if (!width || !height) return;
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      element.width = Math.round(width * ratio);
      element.height = Math.round(height * ratio);
      context.scale(ratio, ratio);
      const scale = Math.min(width, height);
      const centerX = width * .53;
      const centerY = height * .48;

      for (let index = 0; index < 310; index++) {
        const x = ((index * .6180339887) % 1) * width;
        const y = ((index * .7548776662) % 1) * height;
        context.fillStyle = index % 9 === 0 ? "rgba(185, 236, 215, .48)" : "rgba(171, 204, 198, .13)";
        context.fillRect(x, y, index % 11 === 0 ? 2 : 1, index % 11 === 0 ? 2 : 1);
      }

      context.save();
      context.translate(centerX, centerY);
      context.rotate(-.45);
      for (let index = 0; index < 35; index++) {
        const radius = scale * (.13 + index * .0105);
        context.strokeStyle = index % 5 === 0 ? "rgba(181, 255, 209, .34)" : "rgba(140, 228, 189, .16)";
        context.beginPath();
        context.ellipse(0, 0, radius, radius * (.40 + index * .011), index * .041, 0, Math.PI * 2);
        context.stroke();
      }
      context.restore();

      const glow = context.createRadialGradient(centerX, centerY, 2, centerX, centerY, scale * .20);
      glow.addColorStop(0, "rgba(220, 255, 224, .22)");
      glow.addColorStop(.4, "rgba(141, 245, 185, .07)");
      glow.addColorStop(1, "rgba(141, 245, 185, 0)");
      context.fillStyle = glow;
      context.fillRect(0, 0, width, height);

      const nodes = [[.53, .48], [.79, .27], [.28, .62], [.74, .70], [.39, .22]];
      for (const [index, point] of nodes.entries()) {
        const [x, y] = [point[0] * width, point[1] * height];
        context.strokeStyle = "rgba(196, 250, 217, .35)";
        context.beginPath();
        context.moveTo(centerX, centerY);
        context.lineTo(x, y);
        context.stroke();
        context.beginPath();
        context.arc(x, y, index ? 8 : 14, 0, Math.PI * 2);
        context.stroke();
        context.beginPath();
        context.arc(x, y, index ? 2.5 : 5, 0, Math.PI * 2);
        context.fillStyle = "#d7ffe0";
        context.fill();
      }
    }

    const observer = new ResizeObserver(draw);
    observer.observe(element);
    draw();
    return () => observer.disconnect();
  }, []);

  return <canvas ref={canvas} className="orbit-field" aria-hidden="true" />;
}
