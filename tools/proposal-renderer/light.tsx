// Proposal renderer bound to the generated light theme map.
import theme from '../../themes/demerzel/theme-map-light.json';
import notationCss from '../../themes/demerzel/light/notation.css?inline';
import { proposalCustomization } from './diff-renderer.tsx';

export default proposalCustomization(theme, notationCss);
