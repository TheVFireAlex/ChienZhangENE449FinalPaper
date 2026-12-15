function scale_figure_fonts(fig)
% SCALE_FIGURE_FONTS Increase all figure text sizes for legibility in print.

    fontObjects = findall(fig, '-property', 'FontSize');
    for i = 1:numel(fontObjects)
        obj = fontObjects(i);
        set(obj, 'FontSize', get(obj, 'FontSize') * 1.2);
    end
end
