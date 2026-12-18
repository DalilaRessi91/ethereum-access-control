// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Airdrop {
    address public signer;
    mapping(bytes32 => bool) public claimed;

    constructor() payable {
        signer = msg.sender;
    }

    function claim(address payable to, uint256 amount, uint256 id, uint8 v, bytes32 r, bytes32 s) external {
        bytes32 digest = keccak256(abi.encodePacked(address(this), block.chainid, to, amount, id));
        require(!claimed[digest], "claimed");
        require(ecrecover(digest, v, r, s) == signer, "bad signature");
        claimed[digest] = true;
        to.transfer(amount);
    }
}
