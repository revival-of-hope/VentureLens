import {Composition} from 'remotion';
import {VentureLensVideo} from './Video';

export const RemotionRoot = () => <Composition id="VentureLens" component={VentureLensVideo} durationInFrames={4500} fps={30} width={1920} height={1080} defaultProps={{}} />;
