// Proposal renderer bound to the generated dark theme map.
import theme from '../../themes/demerzel/theme-map.json';
import notationCss from '../../themes/demerzel/notation.css?inline';
import { proposalCustomization } from './diff-renderer.tsx';

export default proposalCustomization(theme, notationCss);
